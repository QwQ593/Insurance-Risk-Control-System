"""risk_impl 集成验证脚本

验证 RealRiskPort 是否正确实现 RiskEvalPort 协议。
检查项:
  1. 模块导入完整性
  2. 类实现规范性
  3. 方法签名正确性
  4. 数据流完整性
  5. 返回值合规性
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))


def check_imports():
    print("\n" + "=" * 60)
    print("检查1: 模块导入完整性")
    print("=" * 60)

    try:
        print("导入 enums...")
        from enums import RiskLevel, ReviewPriority, HitRuleSeverity
        print(f"  - RiskLevel: {list(RiskLevel)}")
        print(f"  - ReviewPriority: {list(ReviewPriority)}")
        print(f"  - HitRuleSeverity: {list(HitRuleSeverity)}")

        print("\n导入 risk_input_types...")
        from risk_input_types import ClaimRiskInput, ClaimLineRiskInput

        print("\n导入 risk_types...")
        from risk_types import RiskResult, LineRiskResult, HitRule

        print("\n导入 risk_impl...")
        from risk_impl import RealRiskPort

        print("\n所有模块导入成功")
        return True

    except Exception as e:
        print(f"\n导入失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def check_class_structure():
    print("\n" + "=" * 60)
    print("检查2: 类结构规范性")
    print("=" * 60)

    try:
        from risk_impl import RealRiskPort

        required_methods = ["__init__", "evaluate", "get_instance"]

        for method_name in required_methods:
            if hasattr(RealRiskPort, method_name):
                print(f"方法 {method_name}() 存在")
            else:
                print(f"方法 {method_name}() 缺失")
                return False

        import inspect

        sig = inspect.signature(RealRiskPort.evaluate)
        params = list(sig.parameters.keys())
        print(f"\nevaluate() 参数: {params}")

        expected_params = ["self", "claim_input", "line_inputs"]
        if params == expected_params:
            print("  参数列表正确")
        else:
            print(f"  警告: 期望 {expected_params}")

        print("\n类结构符合规范")
        return True

    except Exception as e:
        print(f"\n检查失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def check_model_loading():
    print("\n" + "=" * 60)
    print("检查3: 模型文件加载")
    print("=" * 60)

    try:
        print("初始化 RealRiskPort...")
        from risk_impl import RealRiskPort

        port = RealRiskPort()

        print(f"\n模型加载成功")
        print(f"  - 特征数: {len(port.feature_names)}")
        print(f"  - 风险阈值: {port.risk_thresholds}")

        print("\n模型加载完成")
        return port

    except FileNotFoundError as e:
        print(f"\n模型文件缺失: {e}")
        return None
    except Exception as e:
        print(f"\n加载失败: {e}")
        import traceback
        traceback.print_exc()
        return None


def check_data_flow(port):
    print("\n" + "=" * 60)
    print("检查4: 数据流完整性")
    print("=" * 60)

    try:
        from risk_input_types import ClaimRiskInput, ClaimLineRiskInput

        print("构造测试数据...")

        claim = ClaimRiskInput(
            claim_id="TEST_CLM_20260518_001",
            source_claim_no="CS202605180001",
            submission_no=1,
            member_type="个人",
            created_at="2026-05-18 10:00:00",
        )
        print(f"  - 案件ID: {claim.claim_id}")

        lines = [
            ClaimLineRiskInput(
                line_id="L_001",
                sub_amt=5000.0,
                owner_pay_amt=1000.0,
                social_pay_amt=3000.0,
                diag_code="E1100",
                prov_code="H001",
                prov_level="三级",
                ben_type="住院",
                incur_date_from="2026-05-01",
                incur_date_to="2026-05-05",
            ),
            ClaimLineRiskInput(
                line_id="L_002",
                sub_amt=2500.0,
                owner_pay_amt=500.0,
                social_pay_amt=1500.0,
                diag_code="I1099",
                prov_code="H002",
                prov_level="二级",
                ben_type="住院",
                incur_date_from="2026-05-02",
                incur_date_to="2026-05-04",
            ),
        ]
        print(f"  - 明细数: {len(lines)}")

        print("\n调用 evaluate()...")
        risk_result, line_results = port.evaluate(claim, lines)

        print("\n接收整单结果...")
        print(f"  - 综合评分: {risk_result.overall_score:.1f}")
        print(f"  - 综合等级: {risk_result.overall_level.value}")
        print(f"  - 复核优先级: {risk_result.review_priority.value}")
        print(f"  - 说明: {risk_result.summary[:60]}...")

        print("\n接收明细结果...")
        if len(line_results) != len(lines):
            print(f"  明细数不匹配! 输入{len(lines)}, 输出{len(line_results)}")
            return False

        for i, lr in enumerate(line_results):
            print(f"  - 明细{i + 1}: 评分{lr.line_score:.1f}, 等级{lr.line_level.value}")

        print("\n数据流完整无缺")
        return True

    except Exception as e:
        print(f"\n数据流失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def check_return_types(port):
    print("\n" + "=" * 60)
    print("检查5: 返回值规范性")
    print("=" * 60)

    try:
        from risk_input_types import ClaimRiskInput, ClaimLineRiskInput
        from risk_types import RiskResult, LineRiskResult
        from enums import RiskLevel, ReviewPriority

        claim = ClaimRiskInput(
            claim_id="TEST",
            submission_no=1,
        )

        lines = [
            ClaimLineRiskInput(
                line_id="L1",
                sub_amt=1000.0,
            )
        ]

        print("调用 evaluate()...")
        risk_result, line_results = port.evaluate(claim, lines)

        print("\n检查返回类型...")

        if not isinstance(risk_result, RiskResult):
            print(f"  第一个返回值类型错误: {type(risk_result)}")
            return False
        print(f"  RiskResult: {type(risk_result).__name__}")

        if not isinstance(line_results, list):
            print(f"  第二个返回值类型错误: {type(line_results)}")
            return False

        if len(line_results) > 0 and not isinstance(line_results[0], LineRiskResult):
            print(f"  列表元素类型错误: {type(line_results[0])}")
            return False
        print(f"  list[LineRiskResult]: 正确")

        print("\n检查字段类型...")

        checks = [
            ("overall_score", float, risk_result.overall_score),
            ("overall_level", RiskLevel, risk_result.overall_level),
            ("review_priority", ReviewPriority, risk_result.review_priority),
            ("summary", str, risk_result.summary),
        ]

        for field_name, expected_type, value in checks:
            if not isinstance(value, expected_type):
                print(
                    f"  {field_name}: 期望{expected_type.__name__}, 得到{type(value).__name__}"
                )
                return False
            print(f"  {field_name}: {expected_type.__name__}")

        print("\n检查评分范围...")
        if not (0 <= risk_result.overall_score <= 100):
            print(f"  overall_score超出范围: {risk_result.overall_score}")
            return False
        print(f"  overall_score in [0, 100]: {risk_result.overall_score:.1f}")

        for i, lr in enumerate(line_results):
            if not (0 <= lr.line_score <= 100):
                print(f"  line_results[{i}].line_score超出范围: {lr.line_score}")
                return False
        print(f"  所有line_score in [0, 100]")

        print("\n返回值规范完整")
        return True

    except Exception as e:
        print(f"\n检查失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    print("\n")
    print("=" * 60)
    print("  risk_impl 集成验证脚本")
    print("=" * 60)

    results = {}

    results["导入"] = check_imports()
    if not results["导入"]:
        print("\n导入失败，中止检查")
        return False

    results["类结构"] = check_class_structure()
    if not results["类结构"]:
        print("\n类结构异常，中止检查")
        return False

    port = check_model_loading()
    results["模型加载"] = port is not None
    if port is None:
        print("\n模型加载失败，中止检查")
        return False

    results["数据流"] = check_data_flow(port)
    results["返回值"] = check_return_types(port)

    print("\n" + "=" * 60)
    print("检查总结")
    print("=" * 60)

    for check_name, result in results.items():
        status = "通过" if result else "失败"
        print(f"{check_name}: {status}")

    all_passed = all(results.values())

    print("\n" + "=" * 60)
    if all_passed:
        print("集成验证: 完全成功")
    else:
        print("集成验证: 有问题需要修复")
    print("=" * 60 + "\n")

    return all_passed


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
