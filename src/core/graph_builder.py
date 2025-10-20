# -*- coding: utf-8 -*-
"""
统一图构建器
支持多学科金融知识图谱构建和分析
"""

import json
import networkx as nx
import logging
from typing import List, Dict, Any, Tuple, Optional, Set
from dataclasses import dataclass, asdict
from pathlib import Path
import numpy as np

# 配置日志
logger = logging.getLogger(__name__)

@dataclass
class GraphStatistics:
    """图统计数据"""
    total_nodes: int
    total_edges: int
    connected_components: int
    density: float
    average_degree: float
    max_degree: int
    edge_types: Dict[str, int]

class UnifiedGraphBuilder:
    """统一图构建器"""

    def __init__(self):
        self.graph = nx.DiGraph()
        self.node_importance_cache = {}
        self.path_cache = {}

    def build_graph_from_knowledge(self, knowledge_data_list: List[Dict[str, Any]]) -> nx.DiGraph:
        """从知识数据构建图"""
        logger.info(f"开始构建知识图谱，处理 {len(knowledge_data_list)} 个文档")

        # 重置图
        self.graph = nx.DiGraph()

        # 统计信息
        total_entities = 0
        total_relations = 0
        total_hierarchies = 0
        subject_areas = set()

        for knowledge_data in knowledge_data_list:
            doc_info = knowledge_data.get('document_info', {})
            subject_area = doc_info.get('subject_area', '通用')
            subject_areas.add(subject_area)

            # 添加节点
            entities = knowledge_data.get('entities', [])
            for entity_data in entities:
                self._add_entity_node(entity_data)
                total_entities += 1

            # 添加关系边
            relations = knowledge_data.get('relations', [])
            for relation_data in relations:
                self._add_relation_edge(relation_data)
                total_relations += 1

            # 添加层次关系边
            hierarchies = knowledge_data.get('hierarchies', [])
            for hierarchy_data in hierarchies:
                self._add_hierarchy_edge(hierarchy_data)
                total_hierarchies += 1

        # 添加图级别的元数据
        self.graph.graph['metadata'] = {
            'total_entities': total_entities,
            'total_relations': total_relations,
            'total_hierarchies': total_hierarchies,
            'subject_areas': list(subject_areas),
            'document_count': len(knowledge_data_list),
            'build_timestamp': self._get_timestamp()
        }

        # 计算图统计信息
        stats = self.get_graph_statistics()
        logger.info(f"图构建完成: {stats.total_nodes} 节点, {stats.total_edges} 边, "
                   f"{stats.connected_components} 连通分量, 密度 {stats.density:.4f}")

        return self.graph

    def _add_entity_node(self, entity_data: Dict[str, Any]):
        """添加实体节点"""
        name = entity_data['name']

        # 合并节点属性
        if name in self.graph.nodes:
            existing = self.graph.nodes[name]
            # 更新置信度为最大值
            existing['confidence'] = max(existing.get('confidence', 0), entity_data.get('confidence', 0))
            # 合并来源
            sources = existing.get('sources', [])
            if entity_data.get('source') not in sources:
                sources.append(entity_data.get('source'))
            existing['sources'] = sources
            # 合并学科领域
            subject_areas = existing.get('subject_areas', [])
            if entity_data.get('subject_area') not in subject_areas:
                subject_areas.append(entity_data.get('subject_area'))
            existing['subject_areas'] = subject_areas
        else:
            # 新节点
            self.graph.add_node(name, **{
                'category': entity_data.get('category', '其他概念'),
                'description': entity_data.get('description', ''),
                'confidence': entity_data.get('confidence', 0),
                'sources': [entity_data.get('source', '')],
                'slide_numbers': [entity_data.get('slide_number', 0)],
                'subject_areas': [entity_data.get('subject_area', '')],
                'type': 'entity'
            })

    def _add_relation_edge(self, relation_data: Dict[str, Any]):
        """添加关系边"""
        subject = relation_data['subject']
        predicate = relation_data['predicate']
        obj = relation_data['object']

        # 确保节点存在
        if subject not in self.graph.nodes:
            self.graph.add_node(subject, type='entity', category='未知')
        if obj not in self.graph.nodes:
            self.graph.add_node(obj, type='entity', category='未知')

        # 添加边
        edge_data = {
            'predicate': predicate,
            'confidence': relation_data.get('confidence', 0),
            'sources': [relation_data.get('source', '')],
            'slide_numbers': [relation_data.get('slide_number', 0)],
            'subject_areas': [relation_data.get('subject_area', '')],
            'type': 'relation'
        }

        # 如果边已存在，合并属性
        if self.graph.has_edge(subject, obj):
            existing_edge = self.graph.edges[subject, obj]
            # 合并置信度
            edge_data['confidence'] = max(existing_edge.get('confidence', 0), edge_data['confidence'])
            # 合并来源
            existing_sources = existing_edge.get('sources', [])
            for source in edge_data['sources']:
                if source not in existing_sources:
                    existing_sources.append(source)
            edge_data['sources'] = existing_sources

        self.graph.add_edge(subject, obj, **edge_data)

    def _add_hierarchy_edge(self, hierarchy_data: Dict[str, Any]):
        """添加层次关系边"""
        parent = hierarchy_data['parent']
        child = hierarchy_data['child']
        relation_type = hierarchy_data['relation_type']

        # 确保节点存在
        if parent not in self.graph.nodes:
            self.graph.add_node(parent, type='entity', category='概念')
        if child not in self.graph.nodes:
            self.graph.add_node(child, type='entity', category='概念')

        # 添加层次边
        edge_data = {
            'predicate': f'层次关系_{relation_type}',
            'confidence': hierarchy_data.get('confidence', 0),
            'sources': [hierarchy_data.get('source', '')],
            'slide_numbers': [hierarchy_data.get('slide_number', 0)],
            'subject_areas': [hierarchy_data.get('subject_area', '')],
            'relation_type': relation_type,
            'type': 'hierarchy'
        }

        self.graph.add_edge(parent, child, **edge_data)

    def get_graph_statistics(self) -> GraphStatistics:
        """获取图统计信息"""
        if not self.graph.nodes():
            return GraphStatistics(0, 0, 0, 0, 0, 0, {})

        total_nodes = self.graph.number_of_nodes()
        total_edges = self.graph.number_of_edges()

        # 连通分量
        connected_components = nx.number_weakly_connected_components(self.graph)

        # 密度
        density = nx.density(self.graph)

        # 平均度数
        degrees = [self.graph.degree(node) for node in self.graph.nodes()]
        average_degree = np.mean(degrees) if degrees else 0
        max_degree = max(degrees) if degrees else 0

        # 边类型统计
        edge_types = {}
        for u, v, data in self.graph.edges(data=True):
            predicate = data.get('predicate', '未知')
            edge_types[predicate] = edge_types.get(predicate, 0) + 1

        return GraphStatistics(
            total_nodes=total_nodes,
            total_edges=total_edges,
            connected_components=connected_components,
            density=density,
            average_degree=average_degree,
            max_degree=max_degree,
            edge_types=edge_types
        )

    def get_important_nodes(self, top_n: int = 10) -> List[Dict[str, Any]]:
        """获取重要节点"""
        if self.graph.number_of_nodes() == 0:
            return []

        # 计算多种中心性指标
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

        # 排序并获取前N个
        sorted_nodes = sorted(node_scores.items(), key=lambda x: x[1], reverse=True)[:top_n]

        important_nodes = []
        for node, score in sorted_nodes:
            node_data = self.graph.nodes[node]
            important_nodes.append({
                'node': node,
                'score': score,
                'degree': self.graph.degree(node),
                'category': node_data.get('category', '未知'),
                'description': node_data.get('description', ''),
                'subject_areas': node_data.get('subject_areas', [])
            })

        return important_nodes

    def find_related_concepts(self, concept: str) -> Dict[str, List[Dict[str, Any]]]:
        """查找相关概念"""
        if concept not in self.graph.nodes:
            return {
                'direct_relations': [],
                'hierarchical_relations': [],
                'indirect_relations': []
            }

        # 直接关系
        direct_relations = []
        for neighbor in self.graph.neighbors(concept):
            edge_data = self.graph.edges[concept, neighbor]
            direct_relations.append({
                'concept': neighbor,
                'relation': edge_data.get('predicate', '相关'),
                'confidence': edge_data.get('confidence', 0),
                'type': edge_data.get('type', 'relation')
            })

        # 指向当前节点的关系
        for predecessor in self.graph.predecessors(concept):
            if predecessor != concept:  # 避免自环
                edge_data = self.graph.edges[predecessor, concept]
                direct_relations.append({
                    'concept': predecessor,
                    'relation': f"被{edge_data.get('predicate', '相关')}",
                    'confidence': edge_data.get('confidence', 0),
                    'type': edge_data.get('type', 'relation')
                })

        # 层次关系
        hierarchical_relations = []
        for neighbor in self.graph.neighbors(concept):
            edge_data = self.graph.edges[concept, neighbor]
            if edge_data.get('type') == 'hierarchy':
                hierarchical_relations.append({
                    'concept': neighbor,
                    'relation': edge_data.get('relation_type', '相关'),
                    'confidence': edge_data.get('confidence', 0)
                })

        # 间接关系（二度邻居）
        indirect_relations = []
        direct_neighbors = set(self.graph.neighbors(concept)) | set(self.graph.predecessors(concept))

        for neighbor in direct_neighbors:
            for second_neighbor in self.graph.neighbors(neighbor):
                if (second_neighbor != concept and
                    second_neighbor not in direct_neighbors and
                    second_neighbor in self.graph.nodes):

                    edge_data = self.graph.edges[neighbor, second_neighbor]
                    indirect_relations.append({
                        'concept': second_neighbor,
                        'relation': f"通过{neighbor}间接{edge_data.get('predicate', '相关')}",
                        'confidence': edge_data.get('confidence', 0) * 0.7,  # 降低置信度
                        'type': 'indirect'
                    })

        return {
            'direct_relations': direct_relations[:10],  # 限制数量
            'hierarchical_relations': hierarchical_relations[:10],
            'indirect_relations': indirect_relations[:10]
        }

    def find_concept_path(self, source: str, target: str, max_depth: int = 5) -> List[List[str]]:
        """查找概念之间的路径"""
        if source not in self.graph.nodes or target not in self.graph.nodes:
            return []

        # 检查缓存
        cache_key = (source, target, max_depth)
        if cache_key in self.path_cache:
            return self.path_cache[cache_key]

        paths = []

        try:
            # 使用最短路径算法
            if nx.has_path(self.graph, source, target):
                shortest_path = nx.shortest_path(self.graph, source, target)
                if len(shortest_path) <= max_depth:
                    paths.append(shortest_path)

            # 如果没有找到路径，尝试其他算法
            if not paths:
                # 使用广度优先搜索
                try:
                    all_paths = list(nx.all_simple_paths(
                        self.graph, source, target, cutoff=max_depth
                    ))
                    # 限制路径数量
                    paths = all_paths[:3]
                except (nx.NetworkXNoPath, nx.NetworkXError):
                    pass

        except Exception as e:
            logger.warning(f"路径查找失败 {source} -> {target}: {str(e)}")

        # 缓存结果
        self.path_cache[cache_key] = paths
        return paths

    def get_subgraph_by_category(self, category: str) -> nx.DiGraph:
        """根据类别获取子图"""
        nodes_in_category = [
            node for node, data in self.graph.nodes(data=True)
            if data.get('category') == category
        ]

        if not nodes_in_category:
            return nx.DiGraph()

        return self.graph.subgraph(nodes_in_category).copy()

    def get_subgraph_by_subject(self, subject_area: str) -> nx.DiGraph:
        """根据学科领域获取子图"""
        nodes_in_subject = [
            node for node, data in self.graph.nodes(data=True)
            if subject_area in data.get('subject_areas', [])
        ]

        if not nodes_in_subject:
            return nx.DiGraph()

        return self.graph.subgraph(nodes_in_subject).copy()

    def analyze_knowledge_structure(self) -> Dict[str, Any]:
        """分析知识结构"""
        if not self.graph.nodes():
            return {}

        analysis = {
            'basic_statistics': asdict(self.get_graph_statistics()),
            'important_concepts': self.get_important_nodes(20),
            'category_distribution': self._analyze_category_distribution(),
            'subject_distribution': self._analyze_subject_distribution(),
            'connectivity_analysis': self._analyze_connectivity(),
            'knowledge_clusters': self._identify_knowledge_clusters()
        }

        return analysis

    def _analyze_category_distribution(self) -> Dict[str, Any]:
        """分析类别分布"""
        categories = {}
        for node, data in self.graph.nodes(data=True):
            category = data.get('category', '未知')
            categories[category] = categories.get(category, 0) + 1

        return {
            'categories': categories,
            'total_categories': len(categories),
            'dominant_category': max(categories.items(), key=lambda x: x[1]) if categories else None
        }

    def _analyze_subject_distribution(self) -> Dict[str, Any]:
        """分析学科分布"""
        subjects = {}
        for node, data in self.graph.nodes(data=True):
            for subject in data.get('subject_areas', []):
                subjects[subject] = subjects.get(subject, 0) + 1

        return {
            'subjects': subjects,
            'total_subjects': len(subjects),
            'interdisciplinary_nodes': len([
                node for node, data in self.graph.nodes(data=True)
                if len(data.get('subject_areas', [])) > 1
            ])
        }

    def _analyze_connectivity(self) -> Dict[str, Any]:
        """分析连通性"""
        if not self.graph.nodes():
            return {}

        # 强连通分量
        strong_components = list(nx.strongly_connected_components(self.graph))
        weak_components = list(nx.weakly_connected_components(self.graph))

        return {
            'strong_components': len(strong_components),
            'weak_components': len(weak_components),
            'largest_component_size': max(len(comp) for comp in weak_components) if weak_components else 0,
            'isolated_nodes': len([node for node in self.graph.nodes() if self.graph.degree(node) == 0])
        }

    def _identify_knowledge_clusters(self) -> List[Dict[str, Any]]:
        """识别知识簇"""
        # 使用简单的社区检测
        try:
            # 转换为无向图进行社区检测
            undirected = self.graph.to_undirected()
            communities = nx.community.greedy_modularity_communities(undirected)

            clusters = []
            for i, community in enumerate(communities):
                if len(community) > 1:  # 只保留有多个节点的社区
                    cluster_nodes = list(community)
                    subgraph = self.graph.subgraph(cluster_nodes)

                    clusters.append({
                        'cluster_id': i,
                        'size': len(cluster_nodes),
                        'nodes': cluster_nodes,
                        'density': nx.density(subgraph),
                        'main_categories': self._get_main_categories(cluster_nodes)
                    })

            # 按大小排序
            clusters.sort(key=lambda x: x['size'], reverse=True)
            return clusters[:10]  # 返回前10个簇

        except Exception as e:
            logger.warning(f"社区检测失败: {str(e)}")
            return []

    def _get_main_categories(self, nodes: List[str]) -> List[str]:
        """获取节点的主要类别"""
        category_counts = {}
        for node in nodes:
            if node in self.graph.nodes:
                category = self.graph.nodes[node].get('category', '未知')
                category_counts[category] = category_counts.get(category, 0) + 1

        # 返回出现频率最高的类别
        sorted_categories = sorted(category_counts.items(), key=lambda x: x[1], reverse=True)
        return [cat for cat, count in sorted_categories[:3]]

    def _get_timestamp(self) -> str:
        """获取时间戳"""
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def save_graph_data(self, output_path: str):
        """保存图数据"""
        output_dir = Path(output_path).parent
        output_dir.mkdir(parents=True, exist_ok=True)

        # 保存NetworkX图数据
        graph_data = nx.node_link_data(self.graph)

        # 添加额外元数据
        full_data = {
            'graph': graph_data,
            'statistics': asdict(self.get_graph_statistics()),
            'analysis': self.analyze_knowledge_structure(),
            'build_info': {
                'timestamp': self._get_timestamp(),
                'node_count': self.graph.number_of_nodes(),
                'edge_count': self.graph.number_of_edges()
            }
        }

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(full_data, f, ensure_ascii=False, indent=2)

        logger.info(f"图数据已保存到: {output_path}")

    def load_graph_data(self, input_path: str) -> bool:
        """加载图数据"""
        try:
            with open(input_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            if 'graph' in data:
                self.graph = nx.node_link_graph(data['graph'])
            else:
                self.graph = nx.node_link_graph(data)

            logger.info(f"图数据已从 {input_path} 加载")
            return True

        except Exception as e:
            logger.error(f"加载图数据失败: {str(e)}")
            return False

    def export_to_csv(self, output_dir: str):
        """导出为CSV格式"""
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        import pandas as pd

        # 导出节点
        nodes_data = []
        for node, data in self.graph.nodes(data=True):
            nodes_data.append({
                'node': node,
                'category': data.get('category', ''),
                'description': data.get('description', ''),
                'confidence': data.get('confidence', 0),
                'subject_areas': ','.join(data.get('subject_areas', [])),
                'sources': ','.join(data.get('sources', []))
            })

        nodes_df = pd.DataFrame(nodes_data)
        nodes_df.to_csv(output_path / 'nodes.csv', index=False, encoding='utf-8')

        # 导出边
        edges_data = []
        for u, v, data in self.graph.edges(data=True):
            edges_data.append({
                'source': u,
                'target': v,
                'predicate': data.get('predicate', ''),
                'confidence': data.get('confidence', 0),
                'type': data.get('type', ''),
                'subject_areas': ','.join(data.get('subject_areas', []))
            })

        edges_df = pd.DataFrame(edges_data)
        edges_df.to_csv(output_path / 'edges.csv', index=False, encoding='utf-8')

        logger.info(f"CSV数据已导出到: {output_dir}")


def main():
    """测试函数"""
    builder = UnifiedGraphBuilder()

    # 创建测试数据
    test_knowledge = [
        {
            'document_info': {
                'file_name': 'test.pptx',
                'subject_area': '货币金融学'
            },
            'entities': [
                {
                    'name': '货币',
                    'category': '货币概念',
                    'description': '价值尺度和流通手段的统一',
                    'confidence': 0.9,
                    'source': 'test.pptx',
                    'subject_area': '货币金融学'
                }
            ],
            'relations': [
                {
                    'subject': '货币',
                    'predicate': '具有功能',
                    'object': '价值尺度',
                    'confidence': 0.8,
                    'source': 'test.pptx',
                    'subject_area': '货币金融学'
                }
            ],
            'hierarchies': []
        }
    ]

    # 构建图
    graph = builder.build_graph_from_knowledge(test_knowledge)
    stats = builder.get_graph_statistics()

    print(f"图构建测试完成:")
    print(f"  节点数: {stats.total_nodes}")
    print(f"  边数: {stats.total_edges}")
    print(f"  连通分量: {stats.connected_components}")


if __name__ == "__main__":
    main()