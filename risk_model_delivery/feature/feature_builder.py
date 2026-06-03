import pandas as pd
import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin
from loguru import logger

class FeatureBuilder(BaseEstimator, TransformerMixin):
    """
    特征构建器：生成有业务意义的衍生特征
    """
    def __init__(self):
        pass

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        logger.info("正在构建衍生特征...")
        X_copy = X.copy()
        original_cols = X_copy.shape[1]

        # 【关键】仅从白名单特征生成衍生特征，确保不会引入泄露
        # 所有源特征都来自 config.FEATURE_CONFIG 中定义的安全特征

        # ========== 金额类衍生 ==========

        # 1. 申请金额的对数变换（处理长尾分布）
        if 'APP_AMT' in X_copy.columns:
            X_copy['log_app_amt'] = np.log1p(X_copy['APP_AMT'])
            logger.info("  ✅ 已生成: log_app_amt")

        # 2. 申请金额分档（风险分层，转为数值）
        if 'APP_AMT' in X_copy.columns:
            app_amt_filled = X_copy['APP_AMT'].fillna(X_copy['APP_AMT'].median())
            X_copy['app_amt_bracket'] = pd.cut(
                app_amt_filled,
                bins=[0, 5000, 20000, 50000, float('inf')],
                labels=[0, 1, 2, 3],
                include_lowest=True
            ).astype(int)
            logger.info("  ✅ 已生成: app_amt_bracket")

        # 3. 年均申请金额（金额 / 年数）
        if 'APP_AMT' in X_copy.columns and 'NO_OF_YR' in X_copy.columns:
            yr_safe = X_copy['NO_OF_YR'].replace(0, 1)
            X_copy['amt_per_year'] = X_copy['APP_AMT'] / yr_safe
            X_copy['log_amt_per_year'] = np.log1p(X_copy['amt_per_year'])
            logger.info("  ✅ 已生成: amt_per_year, log_amt_per_year")

        # 4. 超出日限额比例（CWF_AMT_DAY 是保单约定参数，事前已知，非泄漏）
        if 'APP_AMT' in X_copy.columns and 'CWF_AMT_DAY' in X_copy.columns:
            try:
                daily_limit = pd.to_numeric(X_copy['CWF_AMT_DAY'], errors='coerce').fillna(0)
                daily_limit_safe = daily_limit.replace(0, np.nan)
                X_copy['exceed_daily_limit_ratio'] = np.where(
                    daily_limit_safe.notna(),
                    X_copy['APP_AMT'] / daily_limit_safe,
                    0
                )
                X_copy['has_daily_limit'] = (daily_limit > 0).astype(int)
                logger.info("  ✅ 已生成: exceed_daily_limit_ratio, has_daily_limit")
            except Exception as e:
                logger.warning(f"  ⚠️  无法生成日限额特征: {e}")

        # ========== 时间类衍生 ==========

        # 5. 治疗时间跨度 + 分档
        if 'INCUR_DATE_FROM' in X_copy.columns and 'INCUR_DATE_TO' in X_copy.columns:
            try:
                X_copy['INCUR_DATE_FROM'] = pd.to_datetime(X_copy['INCUR_DATE_FROM'], errors='coerce')
                X_copy['INCUR_DATE_TO'] = pd.to_datetime(X_copy['INCUR_DATE_TO'], errors='coerce')
                X_copy['treatment_days'] = (X_copy['INCUR_DATE_TO'] - X_copy['INCUR_DATE_FROM']).dt.days
                X_copy['treatment_days'] = X_copy['treatment_days'].fillna(0).clip(0, 365).astype(int)
                X_copy['treatment_days_bracket'] = pd.cut(
                    X_copy['treatment_days'],
                    bins=[-1, 0, 7, 30, 90, 365],
                    labels=[0, 1, 2, 3, 4]
                ).astype(int)
                logger.info("  ✅ 已生成: treatment_days, treatment_days_bracket")
            except Exception as e:
                logger.warning(f"  ⚠️  无法生成 treatment_days: {e}")

        # 6. 申请到创建的天数
        if 'CRT_DATE' in X_copy.columns:
            try:
                X_copy['CRT_DATE'] = pd.to_datetime(X_copy['CRT_DATE'], errors='coerce')
                ref_date = X_copy['CRT_DATE'].max() if X_copy['CRT_DATE'].notna().any() else pd.Timestamp.now()
                X_copy['days_since_creation'] = (ref_date - X_copy['CRT_DATE']).dt.days
                X_copy['days_since_creation'] = X_copy['days_since_creation'].fillna(0).astype(int)
                logger.info("  ✅ 已生成: days_since_creation")
            except Exception as e:
                logger.warning(f"  ⚠️  无法生成 days_since_creation: {e}")

        # 7. 出险日期的周期性特征
        if 'INCUR_DATE_FROM' in X_copy.columns:
            try:
                dt = pd.to_datetime(X_copy['INCUR_DATE_FROM'], errors='coerce')
                X_copy['incur_month'] = dt.dt.month.fillna(6).astype(int)
                X_copy['incur_dayofweek'] = dt.dt.dayofweek.fillna(3).astype(int)
                X_copy['incur_quarter'] = dt.dt.quarter.fillna(2).astype(int)
                logger.info("  ✅ 已生成: incur_month, incur_dayofweek, incur_quarter")
            except Exception as e:
                logger.warning(f"  ⚠️  无法生成日期周期性特征: {e}")

        # ========== 业务逻辑类衍生 ==========

        # 8. 是否直付
        if 'SCMA_OID_CL_TYPE' in X_copy.columns:
            X_copy['is_direct_billing'] = (
                X_copy['SCMA_OID_CL_TYPE'].astype(str).str.contains('CL_TYPE_P', na=False)
            ).astype(int)
            logger.info("  ✅ 已生成: is_direct_billing")

        # 9. 医院等级数值编码
        if 'PROV_LEVEL' in X_copy.columns:
            level_map = {
                '一级': 1, '二级': 2, '三级': 3,
                '医保': 4, '非医保': 0, '未评级': -1, '未知': -1,
            }
            X_copy['prov_level_num'] = (
                X_copy['PROV_LEVEL'].map(level_map).fillna(-1).astype(int)
            )
            logger.info("  ✅ 已生成: prov_level_num")

        # 10. 金额 × 医院等级交互
        if 'prov_level_num' in X_copy.columns and 'APP_AMT' in X_copy.columns:
            X_copy['amt_x_prov_level'] = X_copy['APP_AMT'] * X_copy['prov_level_num'].clip(0, 5)
            logger.info("  ✅ 已生成: amt_x_prov_level")

        logger.info(f"衍生特征构建完成：新增 {X_copy.shape[1] - original_cols} 个特征")
        return X_copy