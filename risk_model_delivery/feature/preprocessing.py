import pandas as pd
import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.preprocessing import OrdinalEncoder
from category_encoders import TargetEncoder
from loguru import logger

# 【关键】适配单数文件夹名
from feature.feature_builder import FeatureBuilder

class Winsorizer(BaseEstimator, TransformerMixin):
    """自定义转换器：处理异常值 (Winsorize截断)"""
    def __init__(self, columns=None, limits=(0.01, 0.99)):
        self.columns = columns
        self.limits = limits
        self.lower_bounds_ = {}
        self.upper_bounds_ = {}

    def fit(self, X, y=None):
        if self.columns is None:
            self.columns = X.select_dtypes(include=[np.number]).columns.tolist()
        for col in self.columns:
            if col in X.columns:
                self.lower_bounds_[col] = X[col].quantile(self.limits[0])
                self.upper_bounds_[col] = X[col].quantile(self.limits[1])
        return self

    def transform(self, X):
        X_copy = X.copy()
        for col in self.columns:
            if col in X_copy.columns:
                X_copy[col] = np.clip(X_copy[col], self.lower_bounds_[col], self.upper_bounds_[col])
        return X_copy

class FeaturePreprocessor:
    def __init__(self, feature_config):
        self.cfg = feature_config
        self.numeric_cols = self.cfg['numeric_features']
        self.cat_cols = self.cfg['categorical_features']
        self.ordinal_cols = self.cfg['ordinal_features']
        self.bool_cols = self.cfg['boolean_features']
        
        # 初始化组件
        self.feature_builder = FeatureBuilder()
        self.winsorizer = Winsorizer(columns=self.numeric_cols)
        self.ordinal_encoder = OrdinalEncoder(handle_unknown='use_encoded_value', unknown_value=-1)
        self.target_encoder = TargetEncoder(cols=self.cat_cols, min_samples_leaf=20, smoothing=10)
        
        self.final_feature_names_ = None

    def fit(self, X, y=None):
        logger.info("开始拟合特征预处理器...")
        X_copy = X.copy()
        
        # 1. 构建衍生特征
        X_copy = self.feature_builder.fit_transform(X_copy, y)

        # 1.5 丢弃原始时序列（衍生特征已提取）
        X_copy = X_copy.drop(columns=[c for c in ['INCUR_DATE_FROM', 'INCUR_DATE_TO', 'CRT_DATE']
                                      if c in X_copy.columns], errors='ignore')
        
        # 2. 处理异常值
        self.winsorizer.fit(X_copy)
        X_copy = self.winsorizer.transform(X_copy)
        
        # 3. 处理有序分类
        if self.ordinal_cols and set(self.ordinal_cols).issubset(X_copy.columns):
            self.ordinal_encoder.fit(X_copy[self.ordinal_cols])
            
        # 4. 处理无序分类 (需要y)
        if self.cat_cols and y is not None and set(self.cat_cols).issubset(X_copy.columns):
            self.target_encoder.fit(X_copy[self.cat_cols], y)
            
        logger.success("特征预处理器拟合完成")
        return self

    def transform(self, X):
        logger.info("开始转换特征...")
        X_copy = X.copy()

        # 0. 字符串数值列强制转换（CWF_AMT_DAY 等）
        for col in self.numeric_cols:
            if col in X_copy.columns and X_copy[col].dtype == object:
                X_copy[col] = pd.to_numeric(X_copy[col], errors='coerce').fillna(0)
                logger.info(f"  🔄 已转换: {col} (str→numeric)")
        
        # 1. 构建衍生特征
        X_copy = self.feature_builder.transform(X_copy)

        # 1.5 丢弃原始时序列（衍生特征已提取完毕，datetime 类型无法被后续步骤处理）
        temporal_candidates = ['INCUR_DATE_FROM', 'INCUR_DATE_TO', 'CRT_DATE']
        X_copy = X_copy.drop(columns=[c for c in temporal_candidates if c in X_copy.columns], errors='ignore')
        
        # 2. 处理异常值
        X_copy = self.winsorizer.transform(X_copy)
        
        # 3. 处理布尔特征
        for col in self.bool_cols:
            if col in X_copy.columns:
                X_copy[col] = X_copy[col].astype(int)
        
        # 4. 处理有序分类
        if self.ordinal_cols and set(self.ordinal_cols).issubset(X_copy.columns):
            X_copy[self.ordinal_cols] = self.ordinal_encoder.transform(X_copy[self.ordinal_cols])
        
        # 5. 处理无序分类
        if self.cat_cols and set(self.cat_cols).issubset(X_copy.columns):
            X_copy = X_copy.join(self.target_encoder.transform(X_copy[self.cat_cols]).add_suffix('_te'))
            X_copy = X_copy.drop(columns=self.cat_cols, errors='ignore')
        
        # 6. 填充缺失值
        X_copy = X_copy.fillna(0)
        
        # 保存最终特征名
        if self.final_feature_names_ is None:
            drop_cols = [col for col in ['label', 'id'] if col in X_copy.columns]
            self.final_feature_names_ = [col for col in X_copy.columns if col not in drop_cols]
        
        logger.success(f"特征转换完成，最终特征数: {len(self.final_feature_names_)}")
        return X_copy[self.final_feature_names_]

    def fit_transform(self, X, y=None):
        return self.fit(X, y).transform(X)