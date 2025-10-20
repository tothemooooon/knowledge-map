# -*- coding: utf-8 -*-
"""
货币金融学知识图谱构建模块
使用NetworkX构建图结构并支持图查询和分析
"""

import json
import networkx as nx
from typing import List, Dict, Any, Set, Tuple, Optional
from dataclasses import dataclass
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')  # 使用非交互式后端
import pandas as pd


@dataclass
class GraphStats:
    """图统计数据类"""
    total_nodes: int
    total_edges: int
    node_types: Dict[str, int]
    edge_types: Dict[str, int]
    connected_components: int
    max_degree: int
    avg_degree: float
    density: float


class MonetaryFinanceGraphBuilder:
    """货币金融学知识图谱构建器"""

    def __init__(self):
        self.graph = nx.MultiDiGraph()  # 使用有向多重图
        self.node_attributes = {}
        self.edge_attributes = {}

    def build_graph_from_knowledge_data(self, knowledge_data: Dict[str, Any]) -> nx.MultiDiGraph:
        """从知识数据构建图"""
        print("开始构建知识图谱...")

        # 添加实体节点
        entities = knowledge_data.get('entities', [])
        print(f"添加 {len(entities)} 个实体节点...")
        self._add_entity_nodes(entities)

        # 添加关系边
        relations = knowledge_data.get('relations', [])
        print(f"添加 {len(relations)} 个关系边...")
        self._add_relation_edges(relations)

        # 添加概念层次边
        hierarchies = knowledge_data.get('hierarchies', [])
        print(f"添加 {len(hierarchies)} 个层次关系边...")
        self._add_hierarchy_edges(hierarchies)

        # 添加元数据
        self._add_graph_metadata(knowledge_data)

        print("知识图谱构建完成!")
        return self.graph

    def _add_entity_nodes(self, entities: List[Dict[str, Any]]):
        """添加实体节点"""
        for entity in entities:
            node_id = entity['name']

            # 添加节点属性
            attributes = {
                'type': 'entity',
                'category': entity['category'],
                'description': entity['description'],
                'confidence': entity['confidence'],
                'source': entity['source'],
                'aliases': entity['aliases'],
                'label': entity['name']
            }

            self.graph.add_node(node_id, **attributes)

    def _add_relation_edges(self, relations: List[Dict[str, Any]]):
        """添加关系边"""
        for relation in relations:
            subject = relation['subject']
            predicate = relation['predicate']
            obj = relation['object']

            # 确保节点存在
            if subject not in self.graph:
                self.graph.add_node(subject, type='entity', category='未知')
            if obj not in self.graph:
                self.graph.add_node(obj, type='entity', category='未知')

            # 添加边属性
            attributes = {
                'type': 'relation',
                'predicate': predicate,
                'confidence': relation['confidence'],
                'source': relation['source'],
                'context': relation['context'],
                'label': predicate
            }

            self.graph.add_edge(subject, obj, **attributes)

    def _add_hierarchy_edges(self, hierarchies: List[Dict[str, Any]]):
        """添加概念层次边"""
        for hierarchy in hierarchies:
            parent = hierarchy['parent']
            child = hierarchy['child']
            relation_type = hierarchy['relation_type']

            # 确保节点存在
            if parent not in self.graph:
                self.graph.add_node(parent, type='concept', category='概念')
            if child not in self.graph:
                self.graph.add_node(child, type='concept', category='概念')

            # 添加层次关系边
            attributes = {
                'type': 'hierarchy',
                'relation_type': relation_type,
                'confidence': hierarchy['confidence'],
                'label': relation_type
            }

            self.graph.add_edge(parent, child, **attributes)

    def _add_graph_metadata(self, knowledge_data: Dict[str, Any]):
        """添加图元数据"""
        self.graph.graph['title'] = '货币金融学知识图谱'
        self.graph.graph['description'] = '基于货币金融学PPT课程资料构建的知识图谱'
        self.graph.graph['created_by'] = 'MonetaryFinanceKnowledgeGraph'
        self.graph.graph['statistics'] = knowledge_data.get('statistics', {})
        self.graph.graph['processed_files'] = knowledge_data.get('processed_files', [])

    def get_graph_statistics(self) -> GraphStats:
        """获取图统计信息"""
        if not self.graph.nodes():
            return GraphStats(0, 0, {}, {}, 0, 0, 0.0, 0.0)

        # 节点统计
        node_types = {}
        for node, data in self.graph.nodes(data=True):
            node_type = data.get('category', '未知')
            node_types[node_type] = node_types.get(node_type, 0) + 1

        # 边统计
        edge_types = {}
        for u, v, data in self.graph.edges(data=True):
            edge_type = data.get('predicate', '未知关系')
            edge_types[edge_type] = edge_types.get(edge_type, 0) + 1

        # 度统计
        degrees = [self.graph.degree(node) for node in self.graph.nodes()]
        max_degree = max(degrees) if degrees else 0
        avg_degree = sum(degrees) / len(degrees) if degrees else 0

        # 连通性统计
        if self.graph.is_directed():
            connected_components = nx.number_weakly_connected_components(self.graph)
        else:
            connected_components = nx.number_connected_components(self.graph)

        # 图密度
        density = nx.density(self.graph)

        return GraphStats(
            total_nodes=len(self.graph.nodes()),
            total_edges=len(self.graph.edges()),
            node_types=node_types,
            edge_types=edge_types,
            connected_components=connected_components,
            max_degree=max_degree,
            avg_degree=avg_degree,
            density=density
        )

    def find_related_concepts(self, concept: str, max_depth: int = 2) -> Dict[str, List[str]]:
        """查找相关概念"""
        if concept not in self.graph:
            return {"direct_relations": [], "hierarchical_relations": [], "semantic_relations": []}

        result = {
            "direct_relations": [],
            "hierarchical_relations": [],
            "semantic_relations": []
        }

        # 直接关系
        for neighbor in self.graph.neighbors(concept):
            edge_data = self.graph[concept][neighbor]
            for edge_key, data in edge_data.items():
                relation_type = data.get('predicate', '未知关系')
                result["direct_relations"].append({
                    "concept": neighbor,
                    "relation": relation_type,
                    "confidence": data.get('confidence', 0.0)
                })

        # 反向关系
        for predecessor in self.graph.predecessors(concept):
            edge_data = self.graph[predecessor][concept]
            for edge_key, data in edge_data.items():
                relation_type = data.get('predicate', '未知关系')
                result["direct_relations"].append({
                    "concept": predecessor,
                    "relation": f"反向-{relation_type}",
                    "confidence": data.get('confidence', 0.0)
                })

        # 层次关系
        for neighbor in self.graph.neighbors(concept):
            edge_data = self.graph[concept][neighbor]
            for edge_key, data in edge_data.items():
                if data.get('type') == 'hierarchy':
                    result["hierarchical_relations"].append({
                        "concept": neighbor,
                        "relation": data.get('relation_type', '层次关系'),
                        "confidence": data.get('confidence', 0.0)
                    })

        # 语义关系（基于共同邻居）
        semantic_neighbors = set()
        for neighbor in self.graph.neighbors(concept):
            for second_neighbor in self.graph.neighbors(neighbor):
                if second_neighbor != concept and second_neighbor not in semantic_neighbors:
                    semantic_neighbors.add(second_neighbor)

        for semantic_neighbor in semantic_neighbors:
            # 计算Jaccard相似度
            neighbors_a = set(self.graph.neighbors(concept))
            neighbors_b = set(self.graph.neighbors(semantic_neighbor))
            jaccard_similarity = len(neighbors_a & neighbors_b) / len(neighbors_a | neighbors_b) if neighbors_a | neighbors_b else 0

            if jaccard_similarity > 0.1:  # 设置相似度阈值
                result["semantic_relations"].append({
                    "concept": semantic_neighbor,
                    "relation": "语义相似",
                    "confidence": jaccard_similarity
                })

        return result

    def find_concept_path(self, source: str, target: str) -> List[List[str]]:
        """查找概念之间的路径"""
        if source not in self.graph or target not in self.graph:
            return []

        try:
            # 查找所有最短路径
            paths = list(nx.all_shortest_paths(self.graph, source, target))
            # 限制返回的路径数量
            return paths[:5]
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            return []

    def get_important_nodes(self, top_k: int = 10) -> List[Dict[str, Any]]:
        """获取重要节点（基于中心性指标）"""
        if not self.graph.nodes():
            return []

        # 计算中心性指标
        degree_centrality = nx.degree_centrality(self.graph)
        betweenness_centrality = nx.betweenness_centrality(self.graph)
        closeness_centrality = nx.closeness_centrality(self.graph)

        # 计算综合得分
        node_scores = {}
        for node in self.graph.nodes():
            score = (
                degree_centrality.get(node, 0) * 0.4 +
                betweenness_centrality.get(node, 0) * 0.3 +
                closeness_centrality.get(node, 0) * 0.3
            )
            node_scores[node] = score

        # 排序并返回top_k节点
        sorted_nodes = sorted(node_scores.items(), key=lambda x: x[1], reverse=True)

        result = []
        for node, score in sorted_nodes[:top_k]:
            node_data = self.graph.nodes[node]
            result.append({
                "node": node,
                "score": score,
                "category": node_data.get('category', '未知'),
                "degree": self.graph.degree(node),
                "description": node_data.get('description', '')[:100] + "..." if len(node_data.get('description', '')) > 100 else node_data.get('description', '')
            })

        return result

    def get_subgraph_by_category(self, category: str) -> nx.MultiDiGraph:
        """根据类别获取子图"""
        category_nodes = [
            node for node, data in self.graph.nodes(data=True)
            if data.get('category') == category
        ]

        return self.graph.subgraph(category_nodes).copy()

    def save_graph_data(self, output_path: str):
        """保存图数据"""
        # 保存为JSON格式
        graph_data = nx.node_link_data(self.graph)

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(graph_data, f, ensure_ascii=False, indent=2)

        print(f"图数据已保存到: {output_path}")

    def save_graph_statistics(self, output_path: str):
        """保存图统计信息"""
        stats = self.get_graph_statistics()

        stats_data = {
            "basic_stats": {
                "total_nodes": stats.total_nodes,
                "total_edges": stats.total_edges,
                "connected_components": stats.connected_components,
                "max_degree": stats.max_degree,
                "avg_degree": stats.avg_degree,
                "density": stats.density
            },
            "node_types": stats.node_types,
            "edge_types": stats.edge_types,
            "important_nodes": self.get_important_nodes(20)
        }

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(stats_data, f, ensure_ascii=False, indent=2)

        print(f"图统计信息已保存到: {output_path}")

    def export_to_gephi(self, nodes_path: str, edges_path: str):
        """导出为Gephi格式"""
        # 导出节点
        nodes_data = []
        for node, data in self.graph.nodes(data=True):
            nodes_data.append({
                'Id': node,
                'Label': data.get('label', node),
                'Category': data.get('category', '未知'),
                'Type': data.get('type', 'entity'),
                'Confidence': data.get('confidence', 0.0),
                'Degree': self.graph.degree(node)
            })

        nodes_df = pd.DataFrame(nodes_data)
        nodes_df.to_csv(nodes_path, index=False, encoding='utf-8-sig')

        # 导出边
        edges_data = []
        for u, v, data in self.graph.edges(data=True):
            edges_data.append({
                'Source': u,
                'Target': v,
                'Type': data.get('predicate', '未知关系'),
                'Label': data.get('label', ''),
                'Edge_Type': data.get('type', 'relation'),
                'Confidence': data.get('confidence', 0.0)
            })

        edges_df = pd.DataFrame(edges_data)
        edges_df.to_csv(edges_path, index=False, encoding='utf-8-sig')

        print(f"Gephi格式文件已导出:")
        print(f"  节点文件: {nodes_path}")
        print(f"  边文件: {edges_path}")


def main():
    """测试函数"""
    builder = MonetaryFinanceGraphBuilder()

    # 加载知识图谱数据
    knowledge_graph_path = "../data/graph/monetary_finance_knowledge_graph.json"

    try:
        with open(knowledge_graph_path, 'r', encoding='utf-8') as f:
            knowledge_data = json.load(f)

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

        print(f"\n重要节点 (Top 10):")
        important_nodes = builder.get_important_nodes(10)
        for i, node_info in enumerate(important_nodes, 1):
            print(f"  {i}. {node_info['node']} ({node_info['category']}) - 得分: {node_info['score']:.3f}")

        # 测试查询功能
        test_concept = "货币"
        if test_concept in graph:
            related_concepts = builder.find_related_concepts(test_concept)
            print(f"\n'{test_concept}' 的相关概念:")
            print(f"  直接关系数: {len(related_concepts['direct_relations'])}")
            print(f"  层次关系数: {len(related_concepts['hierarchical_relations'])}")
            print(f"  语义关系数: {len(related_concepts['semantic_relations'])}")

        # 保存结果
        output_dir = "../data/graph"
        builder.save_graph_data(f"{output_dir}/networkx_graph.json")
        builder.save_graph_statistics(f"{output_dir}/graph_statistics.json")

        # 导出Gephi格式
        builder.export_to_gephi(
            f"{output_dir}/gephi_nodes.csv",
            f"{output_dir}/gephi_edges.csv"
        )

    except Exception as e:
        print(f"图构建失败: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()