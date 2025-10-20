# -*- coding: utf-8 -*-
"""
图构建脚本
"""

import os
import sys
import json
from pathlib import Path

# 添加src目录到Python路径
current_dir = Path(__file__).parent
src_dir = current_dir.parent / "src"
sys.path.append(str(src_dir))

from graph_database.graph_builder import MonetaryFinanceGraphBuilder


def build_knowledge_graph():
    """构建货币金融学知识图谱"""
    builder = MonetaryFinanceGraphBuilder()

    # 加载知识图谱数据
    knowledge_graph_path = current_dir.parent / "data" / "graph" / "monetary_finance_knowledge_graph.json"

    try:
        print(f"加载知识图谱数据: {knowledge_graph_path}")
        with open(knowledge_graph_path, 'r', encoding='utf-8') as f:
            knowledge_data = json.load(f)

        # 检查数据结构
        print(f"数据统计:")
        print(f"  实体数量: {len(knowledge_data.get('entities', []))}")
        print(f"  关系数量: {len(knowledge_data.get('relations', []))}")
        print(f"  层次关系数量: {len(knowledge_data.get('hierarchies', []))}")

        print("开始构建图结构...")
        graph = builder.build_graph_from_knowledge_data(knowledge_data)

        # 获取统计信息
        stats = builder.get_graph_statistics()
        print(f"\n图统计信息:")
        print(f"  总节点数: {stats.total_nodes}")
        print(f"  总边数: {stats.total_edges}")
        print(f"  连通分量数: {stats.connected_components}")
        print(f"  最大度数: {stats.max_degree}")
        print(f"  平均度数: {stats.avg_degree:.2f}")
        print(f"  图密度: {stats.density:.4f}")

        print(f"\n节点类型分布:")
        for node_type, count in stats.node_types.items():
            print(f"  {node_type}: {count}")

        print(f"\n边类型分布:")
        for edge_type, count in stats.edge_types.items():
            print(f"  {edge_type}: {count}")

        # 重要节点
        important_nodes = builder.get_important_nodes(10)
        print(f"\n重要节点 (Top 10):")
        for i, node_info in enumerate(important_nodes, 1):
            print(f"  {i}. {node_info['node']} ({node_info['category']}) - 得分: {node_info['score']:.3f}")

        # 测试查询功能
        test_concepts = ["货币", "利率", "金融市场"]
        for concept in test_concepts:
            if concept in graph:
                related_concepts = builder.find_related_concepts(concept)
                print(f"\n'{concept}' 的相关概念:")
                print(f"  直接关系数: {len(related_concepts['direct_relations'])}")
                print(f"  层次关系数: {len(related_concepts['hierarchical_relations'])}")
                print(f"  语义关系数: {len(related_concepts['semantic_relations'])}")

                # 显示前3个直接关系
                if related_concepts['direct_relations']:
                    print(f"  前3个直接关系:")
                    for rel in related_concepts['direct_relations'][:3]:
                        print(f"    - {rel['concept']} ({rel['relation']}) - 置信度: {rel['confidence']:.2f}")

        # 保存结果
        output_dir = current_dir.parent / "data" / "graph"
        output_dir.mkdir(parents=True, exist_ok=True)

        builder.save_graph_data(str(output_dir / "networkx_graph.json"))
        builder.save_graph_statistics(str(output_dir / "graph_statistics.json"))

        # 导出Gephi格式
        builder.export_to_gephi(
            str(output_dir / "gephi_nodes.csv"),
            str(output_dir / "gephi_edges.csv")
        )

        print(f"\n图构建完成! 文件已保存到: {output_dir}")
        return graph

    except Exception as e:
        print(f"图构建失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return None


if __name__ == "__main__":
    build_knowledge_graph()