import os
import numpy as np

# ======================
# 1. 路径配置 (Path Configuration)
# ======================
# 获取当前文件的绝对路径，以此为基准构建其他路径，保证跨平台兼容
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 数据路径
DATA_DIR = os.path.join(BASE_DIR, 'data')
RAW_DATA_PATH = os.path.join(DATA_DIR, 'raw', 'data-14-01.xlsx')
os.makedirs(os.path.join(DATA_DIR, 'raw'), exist_ok=True) # 自动创建文件夹

# 模型保存路径
MODEL_DIR = os.path.join(BASE_DIR, 'saved_models')
os.makedirs(MODEL_DIR, exist_ok=True)

# 具体文件路径
BEST_MODEL_PATH = os.path.join(MODEL_DIR, 'best_lgb_model.pkl')
FEATURE_PIPELINE_PATH = os.path.join(MODEL_DIR, 'feature_pipeline.pkl')
FEATURE_NAMES_PATH = os.path.join(MODEL_DIR, 'feature_names.pkl')
FEATURE_SELECTOR_PATH = os.path.join(MODEL_DIR, 'feature_selector.pkl')
RISK_THRESHOLD_PATH = os.path.join(MODEL_DIR, 'risk_thresholds.pkl')

# 可视化图片保存路径（用于EDA特征选择脚本输出）
FIG_DIR = os.path.join(BASE_DIR, 'evaluation', 'plots')
os.makedirs(FIG_DIR, exist_ok=True)

# ======================
# 2. 全局随机种子 (Random Seed)
# ======================
# 所有涉及随机的地方统一使用此种子，保证结果100%可复现
RANDOM_SEED = 42
np.random.seed(RANDOM_SEED)

# ======================
# 3. 特征定义 (Feature Definitions)
# 【修复版】仅使用理赔申请时可获得的特征，避免数据泄漏
# 【重要】移除所有事后特征（支付、拒赔代码、核算结果等）
# ======================
# 【核心】提前定义好特征类型，后续特征工程直接调用，避免重复代码
FEATURE_CONFIG = {
    # 真实数值特征 (Numerical) - 仅保留申请时的信息
    'numeric_features': [
        'APP_AMT',                   # ✅ 赔付申请金额（申请时已有）
        'FX_RATE',                   # ✅ 汇率（申请时已有）
        'NO_OF_YR',                  # ✅ 年数（申请时已有）
        'CWF_AMT_DAY',               # ✅ 福利项目日限额（保单约定，事前已知）
    ],

    # 真实无序分类特征 (Categorical - Nominal) - 仅保留申请时的信息
    'categorical_features': [
        'BEN_HEAD',                  # ✅ 福利项目（申请时已有）
        'BEN_HEAD_TYPE',             # ✅ 福利项目类型（申请时已有）
        'BEN_TYPE',                  # ✅ 福利类型（申请时已有）
        'DIAG_CODE',                 # ✅ 疾病代码（申请时已有）
        'KIND_CODE',                 # ✅ 险种代码（申请时已有）
        'MBR_TYPE',                  # ✅ 被保险人类型（申请时已有）
        'PROV_LEVEL',                # ✅ 医院等级（申请时已有）
        'PROV_CODE',                 # ✅ 医院代码（申请时已有）
        'PROV_DEPT',                 # ✅ 医院科室（申请时已有）
        'SCMA_OID_COUNTRY_TREATMENT',# ✅ 治疗国家（申请时已有）
        'SCMA_OID_PROD_TYPE',        # ✅ 产品类型（申请时已有）
        'SCMA_OID_CL_TYPE',          # ✅ 理赔类型（M=被保险人/P=直付医院）
    ],

    # 时间特征 (Temporal)
    'temporal_features': [
        'INCUR_DATE_FROM',           # ✅ 出险开始日期
        'INCUR_DATE_TO',             # ✅ 出险结束日期
        'CRT_DATE',                  # ✅ 创建时间（申请时间）
    ],

    # 真实有序分类特征 (Categorical - Ordinal)
    'ordinal_features': [],

    # 布尔特征 (Boolean)
    'boolean_features': [],

    # 标签列 (Label) → 【修复】基于 RJ_CODE_LIST：有拒赔代码=1, 无拒赔代码=0
    'target_col': 'Claim_Rejected',

    # 【数据泄漏记录】以下特征已移除（都是事后特征）：
    # ❌ BEN_SPEND, CL_OWNER_PAY_AMT, CL_SELF_CAT_PAY_AMT, CL_SOCIAL_PAY_AMT: 支付信息
    # ❌ DED_AMT: 免赔扣减（核算时才有）
    # ❌ INVOICE_CNT: 发票数量（核算时才有）
    # ❌ COPAY_PCT: 自负比例（核算时才有）
    # ❌ CL_LINE_STATUS, SCMA_OID_CL_LINE_STATUS: 理赔状态（事后变更）
    # ❌ RJ_CODE_LIST, CODES, MAN_REJ_CODE_DESC_*, MAN_REJ_AMT_*: 拒赔代码（目标变量）
    # ❌ REJECTED_AMT: 拒赔金额（目标变量）
    # ❌ SUB_AMT, TOTAL_RECEIPT_AMT: 发票金额（事后）
    # ❌ INSUR_INVOICE_IND, INVOICE_NO, INVOICE_ID: 发票信息（事后）
    # ❌ PAY_DATE, PAYMENT_AMENT_DATE, FILE_CLOSE_DATE: 支付/结案日期（事后）
    # ❌ PAY_AMT_USD: 赔付金额美元（事后才知道）
    #
    # ✅ 已纠正：CWF_AMT_DAY（日限额）是保单约定参数，事前已知，非泄漏
}

# ======================
# 4. 模型基础参数 (LightGBM Base Params)
# 【完全保留你原本的最优参数】无需修改
# ======================
LGBM_BASE_PARAMS = {
    'objective': 'binary',
    'metric': 'auc',
    'boosting_type': 'gbdt',
    'learning_rate': 0.01,           # 较小的学习率，通常效果更好
    'n_estimators': 1000,             # 最大迭代次数，配合早停使用
    'max_depth': 4,                    # 限制树深度，防止过拟合
    'num_leaves': 12,                  # 叶子节点数，需 < 2^max_depth
    'min_child_samples': 20,           # 叶子节点最小样本数
    'subsample': 0.8,                  # 样本采样率 (Bagging)
    'colsample_bytree': 0.8,           # 特征采样率 (Feature Bagging)
    'reg_alpha': 0.1,                  # L1 正则化
    'reg_lambda': 0.1,                 # L2 正则化
    'random_state': RANDOM_SEED,
    'class_weight': 'balanced',         # 【关键】自动平衡正负样本权重
    'verbose': -1,                      # 关闭训练过程中的冗余日志
    'n_jobs': -1                        # 使用所有CPU核心
}

# ======================
# 5. Optuna 超参数调优配置 (Hyperparameter Tuning)
# 【完全保留你原本的配置】无需修改
# ======================
OPTUNA_CONFIG = {
    'n_trials': 100,                     # 搜索50轮 (时间充裕可设为100)
    'direction': 'maximize',             # 目标：最大化验证集 AUC
    'study_name': 'lgb_claim_risk_study',
    'storage': None                      # 设为 'sqlite:///optuna_study.db' 可保存搜索历史
}

# ======================
# 6. 风险等级阈值 (Risk Thresholds)
# 【完全保留你原本的配置】适配保险拒保业务
# ======================
# 可根据模型最终效果微调
RISK_THRESHOLDS = {
    'low': 30,       # 0-30: 低风险
    'high': 70       # 71-100: 高风险，中间为中风险
}