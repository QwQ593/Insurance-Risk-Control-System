import pandas as pd
import numpy as np
from loguru import logger
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from imblearn.pipeline import Pipeline as ImbPipeline
from imblearn.combine import SMOTEENN
from lightgbm import LGBMClassifier

# 【关键】适配单数文件夹名 + 对接model_definition
from config.config import FEATURE_CONFIG, RANDOM_SEED
from models.model_definition import LGBM_BASE_PARAMS
from feature.preprocessing import FeaturePreprocessor
from feature.feature_selector import FeatureSelector
import lightgbm as lgb  # 新增这行，导入lightgbm核心库

class RiskModelPipeline:
    def __init__(self):
        self.cfg = FEATURE_CONFIG
        self.target_col = self.cfg['target_col']
        
        # 组件初始化
        self.preprocessor = FeaturePreprocessor(self.cfg)
        self.sampler = SMOTEENN(random_state=RANDOM_SEED)
        self.feature_selector = FeatureSelector(threshold='0.5*mean', random_state=RANDOM_SEED)
        self.model = LGBMClassifier(**LGBM_BASE_PARAMS)
        
        self.selected_feature_names_ = None
        logger.info("风控模型 Pipeline 初始化完成")

    def fit(self, X_train, y_train, X_val=None, y_val=None):
        logger.info("="*60)
        logger.info("开始训练端到端 Pipeline")
        logger.info("="*60)
        
        # 采用分步训练策略，支持早停
        return self._fit_step_by_step(X_train, y_train, X_val, y_val)

    def _fit_step_by_step(self, X_train, y_train, X_val, y_val):
        logger.info("采用分步训练策略...")
        
        # 1. 特征预处理
        logger.info("步骤 1/4: 拟合特征预处理器")
        X_train_processed = self.preprocessor.fit_transform(X_train, y_train)
        X_val_processed = self.preprocessor.transform(X_val)
        
        # 2. 样本平衡
        logger.info("步骤 2/4: 样本平衡处理 (SMOTE-ENN)")
        X_train_balanced, y_train_balanced = self.sampler.fit_resample(X_train_processed, y_train)
        logger.info(f"平衡后训练集: {X_train_balanced.shape[0]} 样本")
        
        # 3. 特征选择
        logger.info("步骤 3/4: 特征筛选")
        X_train_selected = self.feature_selector.fit_transform(X_train_balanced, y_train_balanced)
        X_val_selected = self.feature_selector.transform(X_val_processed)
        
        # 保存特征名
        self.selected_feature_names_ = self.feature_selector.selected_features_
        if self.selected_feature_names_ is None:
             self.selected_feature_names_ = [f"f_{i}" for i in range(X_train_selected.shape[1])]

        logger.info(f"筛选后特征数: {X_train_selected.shape[1]}")
        
        # 4. 训练 LightGBM 模型 (带早停)
        logger.info("步骤 4/4: 训练 LightGBM 模型 (带早停)")
        self.model.fit(
            X_train_selected, y_train_balanced,
            eval_set=[(X_val_selected, y_val)],
            eval_metric='auc',
            callbacks=[]
        )
        
        logger.success("分步训练完成！")
        return self

    def predict_proba(self, X):
        X_processed = self.preprocessor.transform(X)
        X_selected = self.feature_selector.transform(X_processed)
        return self.model.predict_proba(X_selected)

    def predict(self, X):
        return (self.predict_proba(X)[:, 1] > 0.5).astype(int)

    def get_risk_score(self, X):
        prob = self.predict_proba(X)[:, 1]
        return (prob * 100).round(1)