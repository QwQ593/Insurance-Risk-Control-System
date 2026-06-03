import sys
from pathlib import Path
from joblib import load

risk_impl_dir = str(Path(__file__).resolve().parent.parent.parent / "current-code-05-18" / "backend" / "service" / "risk_impl")
sys.path.insert(0, risk_impl_dir)

MODEL_DIR = Path(__file__).resolve().parent.parent.parent / "current-code-05-18" / "app_data" / "models"
pipeline = load(MODEL_DIR / "feature_pipeline.pkl")

preprocessor = pipeline
print(f"Pipeline type: {type(preprocessor).__name__}")
print(f"Target encoder: {type(preprocessor.target_encoder).__name__}")
print(f"Target encoder cols: {preprocessor.target_encoder.cols}")
print()

te = preprocessor.target_encoder
if hasattr(te, 'mapping') and te.mapping:
    print("TargetEncoder mapping:")
    for col, mapping in te.mapping.items():
        if hasattr(mapping, 'head'):
            print(f"  {col}: (DataFrame, {len(mapping)} rows)")
            print(mapping.head(3))
        else:
            print(f"  {col}: {mapping}")
        print()
else:
    print("No mapping attribute found")
    print(f"TargetEncoder attributes: {[a for a in dir(te) if not a.startswith('_')]}")

if hasattr(te, 'mean'):
    print(f"\nGlobal mean: {te.mean}")
