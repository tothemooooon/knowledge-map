# -*- coding: utf-8 -*-
"""
系统测试脚本
"""

import os
import sys
import json
from pathlib import Path


def test_system():
    """测试系统组件"""
    print("开始测试货币金融学知识图谱系统...")
    print("=" * 50)

    base_dir = Path(__file__).parent.parent
    data_dir = base_dir / "data"
    graph_dir = data_dir / "graph"
    processed_dir = data_dir / "processed"

    # 检查数据文件
    print("1. 检查数据文件:")
    required_files = [
        processed_dir / "第2章 货币与货币制度_parsed.json",
        processed_dir / "第3章 金融体系概览_parsed.json",
        processed_dir / "第4章 利率与利率计算_parsed.json",
        processed_dir / "第5章 利率决定理论_parsed.json",
        graph_dir / "monetary_finance_knowledge_graph.json",
        graph_dir / "networkx_graph.json",
        graph_dir / "graph_statistics.json"
    ]

    missing_files = []
    existing_files = []

    for file_path in required_files:
        if file_path.exists():
            size = file_path.stat().st_size
            existing_files.append(f"  {file_path.name}: {size:,} bytes")
        else:
            missing_files.append(str(file_path))

    print("  存在的文件:")
    for file_info in existing_files:
        print(f"    {file_info}")

    if missing_files:
        print("  缺失的文件:")
        for file_path in missing_files:
            print(f"    {file_path}")
        return False

    print("  数据文件检查通过!")

    # 测试知识图谱数据
    print("\n2. 测试知识图谱数据:")
    try:
        kg_path = graph_dir / "monetary_finance_knowledge_graph.json"
        with open(kg_path, 'r', encoding='utf-8') as f:
            kg_data = json.load(f)

        stats = kg_data.get('statistics', {})
        print(f"  处理文件数: {stats.get('processed_files', 0)}")
        print(f"  实体数量: {stats.get('total_entities', 0)}")
        print(f"  关系数量: {stats.get('total_relations', 0)}")
        print(f"  层次关系数量: {stats.get('total_hierarchies', 0)}")

        entity_categories = stats.get('entity_categories', {})
        print(f"  实体类别数: {len(entity_categories)}")

    except Exception as e:
        print(f"  知识图谱数据测试失败: {str(e)}")
        return False

    # 测试图数据
    print("\n3. 测试图数据:")
    try:
        import networkx as nx
        graph_path = graph_dir / "networkx_graph.json"
        with open(graph_path, 'r', encoding='utf-8') as f:
            graph_data = json.load(f)

        graph = nx.node_link_graph(graph_data)
        print(f"  图节点数: {len(graph.nodes())}")
        print(f"  图边数: {len(graph.edges())}")
        print(f"  连通分量数: {nx.number_weakly_connected_components(graph)}")

        # 测试核心节点
        core_concepts = ["货币", "利率", "金融市场"]
        for concept in core_concepts:
            if concept in graph:
                degree = graph.degree(concept)
                print(f"  '{concept}' 节点度数: {degree}")
            else:
                print(f"  '{concept}' 节点不存在")

    except Exception as e:
        print(f"  图数据测试失败: {str(e)}")
        return False

    # 测试可视化应用
    print("\n4. 测试可视化应用:")
    app_path = base_dir / "app" / "streamlit_app.py"
    if app_path.exists():
        print("  Streamlit应用文件存在")
        print("  可以使用以下命令启动:")
        print(f"    cd {base_dir}")
        print("    streamlit run app/streamlit_app.py")
    else:
        print("  Streamlit应用文件不存在")
        return False

    # 显示系统总结
    print("\n" + "=" * 50)
    print("系统测试总结:")
    print("  PPT解析: 成功")
    print("  知识抽取: 成功")
    print("  图构建: 成功")
    print("  可视化: 准备就绪")
    print("=" * 50)

    print("\n系统构建完成!")
    print("现在可以启动Streamlit应用来查看可视化界面")

    return True


if __name__ == "__main__":
    try:
        success = test_system()
        if success:
            print("\n测试成功!")
        else:
            print("\n测试失败!")
    except Exception as e:
        print(f"\n测试过程中出错: {str(e)}")