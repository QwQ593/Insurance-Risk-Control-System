import pandas as pd
import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.feature_selection import SelectFromModel
from lightgbm import LGBMClassifier
from loguru import logger

class FeatureSelector(BaseEstimator, TransformerMixin):
    """
    特征筛选器：基于树模型特征重要性筛选
    """
    def __init__(self, threshold='0.5*mean', random_state=42):
        self.threshold = threshold
        self.random_state = random_state
        self.selector = None
        self.selected_features_ = None

    def fit(self, X, y=None):
        logger.info("开始拟合特征筛选器...")
        
        # 用一个轻量的 LightGBM 来评估特征重要性
        estimator = LGBMClassifier(
            n_estimators=100, 
            max_depth=3, 
            random_state=self.random_state, 
            verbose=-1,
            class_weight='balanced'
        )
        
        self.selector = SelectFromModel(
            estimator, 
            threshold=self.threshold,
            prefit=False
        )
        
        self.selector.fit(X, y)
        
        # 保存选中的特征名
        if hasattr(X, 'columns'):
            self.selected_features_ = X.columns[self.selector.get_support()].tolist()
        else:
            self.selected_features_ = None
            
        logger.info(f"特征筛选完成：保留 {len(self.selector.get_support().nonzero()[0])} 个特征")
        return self

    def transform(self, X):
        if self.selector is None:
            raise ValueError("Selector not fitted yet.")
        
        X_selected = self.selector.transform(X)
        
        # 如果是 DataFrame，保留列名
        if hasattr(X, 'columns') and self.selected_features_ is not None:
            return pd.DataFrame(X_selected, columns=self.selected_features_, index=X.index)
        
        return X_selected