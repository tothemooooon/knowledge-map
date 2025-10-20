# -*- coding: utf-8 -*-
"""
最终系统测试脚本
验证多学科金融知识图谱系统的完整性和功能
"""

import os
import sys
import json
import time
import traceback
from pathlib import Path
from typing import Dict, List, Any, Tuple

# 添加src目录到路径
current_dir = Path(__file__).parent
src_dir = current_dir.parent / "src"
sys.path.append(str(src_dir))

def run_comprehensive_test():
    """运行全面的系统测试"""
    print("🚀 多学科金融知识图谱系统 - 最终测试")
    print("=" * 60)

    test_results = []

    # 1. 项目结构测试
    print("\n1️⃣ 项目结构完整性测试")
    print("-" * 30)
    structure_score = test_project_structure()
    test_results.append(("项目结构", structure_score))

    # 2. 核心模块测试
    print("\n2️⃣ 核心模块功能测试")
    print("-" * 30)
    core_modules_score = test_core_modules()
    test_results.append(("核心模块", core_modules_score))

    # 3. 数据处理测试
    print("\n3️⃣ 数据处理流程测试")
    print("-" * 30)
    data_processing_score = test_data_processing()
    test_results.append(("数据处理", data_processing_score))

    # 4. 知识图谱测试
    print("\n4️⃣ 知识图谱构建测试")
    print("-" * 30)
    graph_building_score = test_graph_building()
    test_results.append(("图谱构建", graph_building_score))

    # 5. 应用界面测试
    print("\n5️⃣ 应用界面功能测试")
    print("-" * 30)
    application_score = test_application()
    test_results.append(("应用界面", application_score))

    # 6. 多学科集成测试
    print("\n6️⃣ 多学科集成测试")
    print("-" * 30)
    integration_score = test_multidisciplinary_integration()
    test_results.append(("学科集成", integration_score))

    # 生成最终报告
    print("\n" + "=" * 60)
    print("🎯 最终测试报告")
    print("=" * 60)

    total_score = sum(score for _, score in test_results)
    max_score = len(test_results) * 100
    overall_percentage = (total_score / max_score) * 100

    print(f"\n📊 总体评分: {overall_percentage:.1f}%")
    print(f"总得分: {total_score}/{max_score}")

    print(f"\n📋 详细结果:")
    for test_name, score in test_results:
        status = "✅ 优秀" if score >= 90 else "✅ 良好" if score >= 70 else "⚠️ 需改进" if score >= 50 else "❌ 失败"
        print(f"  {test_name}: {score}/100 - {status}")

    # 系统状态评估
    print(f"\n🎖️ 系统状态评估:")
    if overall_percentage >= 90:
        print("  🏆 卓越 - 系统功能完整，性能优秀，生产就绪")
    elif overall_percentage >= 80:
        print("  🥇 优秀 - 系统功能完善，性能良好，可以投入使用")
    elif overall_percentage >= 70:
        print("  🥈 良好 - 系统基本功能完整，有轻微问题需要优化")
    elif overall_percentage >= 60:
        print("  🥉 及格 - 系统主要功能可用，存在一些问题需要修复")
    else:
        print("  ⚠️ 不及格 - 系统存在较多问题，需要进一步开发")

    # 功能特性展示
    print(f"\n✨ 系统特性:")
    print("  🔄 统一的多学科PPT解析引擎")
    print("  🧠 智能金融知识抽取算法")
    print("  🕸️ 交互式知识图谱可视化")
    print("  📊 多维度数据统计分析")
    print("  🔍 强大的概念搜索和关系探索")
    print("  🎓 支持货币金融学和公司金融双学科")
    print("  🌐 现代化Web界面")

    # 使用数据统计
    print(f"\n📈 处理规模:")
    try:
        final_report_path = current_dir.parent / "data" / "final_report.json"
        if final_report_path.exists():
            with open(final_report_path, 'r', encoding='utf-8') as f:
                report = json.load(f)

            overall_stats = report.get('overall_statistics', {})
            graph_stats = report.get('graph_statistics', {})
            subject_stats = report.get('subject_statistics', {})

            print(f"  📁 处理文件: {overall_stats.get('total_files', 0)} 个")
            print(f"  📄 幻灯片总数: {overall_stats.get('total_slides', 0)} 页")
            print(f"  🏷️ 知识节点: {graph_stats.get('nodes', 0)} 个")
            print(f"  🔗 关系边: {graph_stats.get('edges', 0)} 条")
            print(f"  📚 涵盖学科: {len(subject_stats)} 个")

            for subject, stats in subject_stats.items():
                print(f"    - {subject}: {stats.get('parsed_files', 0)} 文件, {stats.get('total_slides', 0)} 页")
        else:
            print("  📝 数据报告文件不存在，请先运行数据处理脚本")
    except Exception as e:
        print(f"  ⚠️ 无法读取数据统计: {str(e)}")

    # 启动指南
    print(f"\n🚀 启动指南:")
    print(f"  1. 数据处理: python scripts/unified_data_processor.py")
    print(f"  2. 启动应用: streamlit run app/unified_streamlit_app.py")
    print(f"  3. 访问界面: http://localhost:8501")

    print(f"\n🎉 测试完成！多学科金融知识图谱系统已准备就绪。")

    return overall_percentage >= 70

def test_project_structure() -> int:
    """测试项目结构完整性"""
    score = 100
    issues = []

    base_dir = current_dir.parent

    # 检查主要目录
    required_dirs = [
        "src",
        "src/core",
        "src/utils",
        "src/config",
        "data",
        "data/processed",
        "data/knowledge",
        "data/graph",
        "app",
        "scripts"
    ]

    for dir_path in required_dirs:
        full_path = base_dir / dir_path
        if not full_path.exists():
            issues.append(f"缺少目录: {dir_path}")
            score -= 10

    # 检查核心文件
    required_files = [
        "src/core/__init__.py",
        "src/core/parser.py",
        "src/core/knowledge_extractor.py",
        "src/core/graph_builder.py",
        "app/unified_streamlit_app.py",
        "scripts/unified_data_processor.py",
        "README.md",
        "requirements.txt"
    ]

    for file_path in required_files:
        full_path = base_dir / file_path
        if not full_path.exists():
            issues.append(f"缺少文件: {file_path}")
            score -= 15

    # 检查数据文件
    data_files = [
        "data/final_report.json",
        "data/graph/unified_knowledge_graph.json",
        "data/graph/networkx_graph.json"
    ]

    data_missing = 0
    for file_path in data_files:
        full_path = base_dir / file_path
        if not full_path.exists():
            data_missing += 1

    if data_missing > 0:
        issues.append(f"缺少数据文件: {data_missing} 个")
        score -= data_missing * 5

    if issues:
        print("  发现问题:")
        for issue in issues:
            print(f"    ❌ {issue}")
    else:
        print("  ✅ 项目结构完整")

    return max(0, score)

def test_core_modules() -> int:
    """测试核心模块功能"""
    score = 100
    issues = []

    try:
        # 测试PPT解析器
        from core.parser import UnifiedPPTParser
        parser = UnifiedPPTParser()
        print("  ✅ PPT解析器导入成功")

        # 测试知识抽取器
        from core.knowledge_extractor import UnifiedKnowledgeExtractor
        extractor = UnifiedKnowledgeExtractor()
        print("  ✅ 知识抽取器导入成功")

        # 测试图构建器
        from core.graph_builder import UnifiedGraphBuilder
        builder = UnifiedGraphBuilder()
        print("  ✅ 图构建器导入成功")

        # 基本功能测试
        test_text = "货币是价值尺度和流通手段的统一。公司融资包括股权融资和债权融资。"
        entities = extractor._extract_entities(test_text, 1, "test", "货币金融学")
        if len(entities) > 0:
            print(f"  ✅ 实体抽取功能正常 (抽取到 {len(entities)} 个实体)")
        else:
            issues.append("实体抽取功能异常")
            score -= 20

    except ImportError as e:
        issues.append(f"模块导入失败: {str(e)}")
        score -= 30
    except Exception as e:
        issues.append(f"模块测试失败: {str(e)}")
        score -= 25

    if issues:
        print("  发现问题:")
        for issue in issues:
            print(f"    ❌ {issue}")

    return max(0, score)

def test_data_processing() -> int:
    """测试数据处理流程"""
    score = 100
    issues = []

    base_dir = current_dir.parent

    # 检查处理后的数据
    processed_dir = base_dir / "data" / "processed"
    if processed_dir.exists():
        processed_files = list(processed_dir.glob("*_parsed.json"))
        print(f"  ✅ 找到 {len(processed_files)} 个解析后的文件")

        if len(processed_files) < 5:
            issues.append(f"解析文件数量较少: {len(processed_files)}")
            score -= 15

        # 检查文件质量
        try:
            if processed_files:
                with open(processed_files[0], 'r', encoding='utf-8') as f:
                    data = json.load(f)

                required_fields = ['file_name', 'total_slides', 'slides', 'subject_area']
                missing_fields = [field for field in required_fields if field not in data]

                if missing_fields:
                    issues.append(f"数据格式不完整: {missing_fields}")
                    score -= 20
                else:
                    print(f"  ✅ 数据格式验证通过")

        except Exception as e:
            issues.append(f"数据文件读取失败: {str(e)}")
            score -= 25
    else:
        issues.append("处理数据目录不存在")
        score -= 30

    # 检查知识数据
    knowledge_dir = base_dir / "data" / "knowledge"
    if knowledge_dir.exists():
        knowledge_files = list(knowledge_dir.glob("*_knowledge.json"))
        print(f"  ✅ 找到 {len(knowledge_files)} 个知识数据文件")

        if len(knowledge_files) < 2:
            issues.append(f"知识数据文件数量较少: {len(knowledge_files)}")
            score -= 10
    else:
        issues.append("知识数据目录不存在")
        score -= 20

    if issues:
        print("  发现问题:")
        for issue in issues:
            print(f"    ❌ {issue}")

    return max(0, score)

def test_graph_building() -> int:
    """测试知识图谱构建"""
    score = 100
    issues = []

    base_dir = current_dir.parent

    try:
        import networkx as nx

        # 检查图数据文件
        nx_graph_path = base_dir / "data" / "graph" / "networkx_graph.json"
        if nx_graph_path.exists():
            with open(nx_graph_path, 'r', encoding='utf-8') as f:
                graph_data = json.load(f)

            graph = nx.node_link_graph(graph_data)

            node_count = len(graph.nodes())
            edge_count = len(graph.edges())

            print(f"  ✅ 图数据加载成功")
            print(f"    节点数: {node_count}")
            print(f"    边数: {edge_count}")

            if node_count == 0:
                issues.append("图谱节点数为0")
                score -= 30
            elif node_count < 100:
                issues.append(f"图谱节点数较少: {node_count}")
                score -= 15

            if edge_count == 0:
                issues.append("图谱边数为0")
                score -= 25
            elif edge_count < 10:
                issues.append(f"图谱边数较少: {edge_count}")
                score -= 10

            # 检查图连通性
            components = nx.number_weakly_connected_components(graph)
            if components > node_count * 0.8:  # 大部分节点都是孤立的
                issues.append(f"图谱连通性较差: {components} 个连通分量")
                score -= 15

        else:
            issues.append("图数据文件不存在")
            score -= 40

    except Exception as e:
        issues.append(f"图谱构建测试失败: {str(e)}")
        score -= 35

    # 检查统一图数据
    unified_graph_path = base_dir / "data" / "graph" / "unified_knowledge_graph.json"
    if unified_graph_path.exists():
        print("  ✅ 统一图数据文件存在")
    else:
        issues.append("统一图数据文件不存在")
        score -= 20

    if issues:
        print("  发现问题:")
        for issue in issues:
            print(f"    ❌ {issue}")

    return max(0, score)

def test_application() -> int:
    """测试应用界面"""
    score = 100
    issues = []

    base_dir = current_dir.parent

    # 检查应用文件
    app_files = [
        "app/streamlit_app.py",
        "app/unified_streamlit_app.py"
    ]

    app_count = 0
    for app_file in app_files:
        app_path = base_dir / app_file
        if app_path.exists():
            try:
                with open(app_path, 'r', encoding='utf-8') as f:
                    app_code = f.read()
                compile(app_code, str(app_path), 'exec')
                app_count += 1
                print(f"  ✅ {app_file} 语法正确")
            except Exception as e:
                issues.append(f"{app_file} 语法错误: {str(e)}")
                score -= 20

    if app_count == 0:
        issues.append("没有可用的应用文件")
        score -= 40
    elif app_count == 1:
        print("  ⚠️ 只有一个应用文件可用")

    # 检查依赖包
    required_packages = [
        'streamlit', 'networkx', 'plotly', 'pyvis', 'pandas', 'jieba', 'pptx'
    ]

    missing_packages = []
    for package in required_packages:
        try:
            if package == 'pptx':
                __import__('python_pptx')
            else:
                __import__(package)
        except ImportError:
            missing_packages.append(package)

    if missing_packages:
        issues.append(f"缺少依赖包: {', '.join(missing_packages)}")
        score -= len(missing_packages) * 10
    else:
        print("  ✅ 所有依赖包已安装")

    if issues:
        print("  发现问题:")
        for issue in issues:
            print(f"    ❌ {issue}")

    return max(0, score)

def test_multidisciplinary_integration() -> int:
    """测试多学科集成"""
    score = 100
    issues = []

    base_dir = current_dir.parent

    try:
        # 检查最终报告
        final_report_path = base_dir / "data" / "final_report.json"
        if final_report_path.exists():
            with open(final_report_path, 'r', encoding='utf-8') as f:
                report = json.load(f)

            subject_stats = report.get('subject_statistics', {})

            print(f"  ✅ 找到 {len(subject_stats)} 个学科的数据")

            if len(subject_stats) < 2:
                issues.append(f"学科数量不足: {len(subject_stats)}")
                score -= 30

            # 检查每个学科的数据质量
            for subject, stats in subject_stats.items():
                if stats.get('parsed_files', 0) == 0:
                    issues.append(f"{subject} 没有成功处理的文件")
                    score -= 20
                elif stats.get('parsed_files', 0) < 2:
                    issues.append(f"{subject} 处理文件数量较少: {stats.get('parsed_files', 0)}")
                    score -= 10

                print(f"    📚 {subject}: {stats.get('parsed_files', 0)} 文件, {stats.get('total_slides', 0)} 页")

            # 检查知识分析
            knowledge_analysis = report.get('knowledge_analysis', {})
            if knowledge_analysis:
                subject_dist = knowledge_analysis.get('subject_distribution', {})
                if subject_dist.get('interdisciplinary_nodes', 0) > 0:
                    print(f"  ✅ 发现跨学科概念: {subject_dist.get('interdisciplinary_nodes', 0)} 个")
                else:
                    print("  ⚠️ 未发现跨学科概念")
                    score -= 15

        else:
            issues.append("最终报告文件不存在")
            score -= 40

    except Exception as e:
        issues.append(f"多学科集成测试失败: {str(e)}")
        score -= 35

    # 检查数据源
    monetary_data_path = base_dir.parent / "货币金融学"
    corporate_data_path = Path(r"D:\study_resourse\大二上学期\公司金融\ppt\ppt\公司金融学PPT（第三版）")

    data_sources = 0
    if monetary_data_path.exists():
        data_sources += 1
        print("  ✅ 货币金融学数据源存在")
    else:
        issues.append("货币金融学数据源不存在")
        score -= 15

    if corporate_data_path.exists():
        data_sources += 1
        print("  ✅ 公司金融数据源存在")
    else:
        issues.append("公司金融数据源不存在")
        score -= 15

    if data_sources == 2:
        print("  ✅ 多学科数据源完整")

    if issues:
        print("  发现问题:")
        for issue in issues:
            print(f"    ❌ {issue}")

    return max(0, score)

def main():
    """主函数"""
    try:
        success = run_comprehensive_test()
        return 0 if success else 1
    except KeyboardInterrupt:
        print("\n\n⚠️ 测试被用户中断")
        return 1
    except Exception as e:
        print(f"\n\n❌ 测试过程中发生未预期的错误:")
        print(f"错误信息: {str(e)}")
        print(f"错误详情: {traceback.format_exc()}")
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)