# -*- coding: utf-8 -*-
"""
多学科金融知识图谱可视化应用
使用Streamlit创建交互式知识图谱探索界面
支持货币金融学和公司金融
"""

import streamlit as st
import json
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import networkx as nx
from pyvis.network import Network
import streamlit.components.v1 as components
from pathlib import Path
import sys

# 添加src目录到Python路径
current_dir = Path(__file__).parent
src_dir = current_dir.parent / "src"
sys.path.append(str(src_dir))

from core.graph_builder import UnifiedGraphBuilder


class UnifiedKnowledgeGraphApp:
    """统一知识图谱应用类"""

    def __init__(self):
        self.graph_builder = UnifiedGraphBuilder()
        self.graph = None
        self.knowledge_data = None
        self.final_report = None
        self.load_data()

    def load_data(self):
        """加载知识图谱数据"""
        try:
            # 尝试加载统一数据
            unified_graph_path = current_dir.parent / "data" / "graph" / "unified_knowledge_graph.json"
            final_report_path = current_dir.parent / "data" / "final_report.json"
            nx_graph_path = current_dir.parent / "data" / "graph" / "networkx_graph.json"

            # 加载最终报告
            if final_report_path.exists():
                with open(final_report_path, 'r', encoding='utf-8') as f:
                    self.final_report = json.load(f)

            # 加载图数据
            if nx_graph_path.exists():
                with open(nx_graph_path, 'r', encoding='utf-8') as f:
                    graph_data = json.load(f)
                self.graph = nx.node_link_graph(graph_data)

                # 重新初始化graph_builder以使用加载的图
                self.graph_builder.graph = self.graph

            # 加载统一知识数据
            if unified_graph_path.exists():
                with open(unified_graph_path, 'r', encoding='utf-8') as f:
                    self.knowledge_data = json.load(f)

            # 兼容旧数据格式
            if not self.knowledge_data and not self.final_report:
                old_data_path = current_dir.parent / "data" / "graph" / "monetary_finance_knowledge_graph.json"
                if old_data_path.exists():
                    with open(old_data_path, 'r', encoding='utf-8') as f:
                        self.knowledge_data = json.load(f)

        except Exception as e:
            st.error(f"数据加载失败: {str(e)}")

    def run(self):
        """运行应用"""
        st.set_page_config(
            page_title="多学科金融知识图谱",
            page_icon="💰",
            layout="wide",
            initial_sidebar_state="expanded"
        )

        st.title("💰 多学科金融知识图谱")
        st.markdown("### 货币金融学 + 公司金融")
        st.markdown("---")

        if not self.graph and not self.final_report:
            st.error("❌ 无法加载知识图谱数据，请先运行数据处理脚本")
            st.info("💡 运行命令: `python scripts/unified_data_processor.py`")
            return

        # 侧边栏
        self.sidebar()

        # 主内容区
        tab1, tab2, tab3, tab4, tab5 = st.tabs([
            "📊 数据概览",
            "🕸️ 知识图谱",
            "🔍 概念查询",
            "📈 统计分析",
            "🎓 学科分析"
        ])

        with tab1:
            self.show_overview()

        with tab2:
            self.show_knowledge_graph()

        with tab3:
            self.show_concept_search()

        with tab4:
            self.show_statistics()

        with tab5:
            self.show_subject_analysis()

    def sidebar(self):
        """侧边栏"""
        st.sidebar.title("🎛️ 控制面板")

        # 学科选择
        st.sidebar.markdown("### 📚 学科筛选")
        self.selected_subject = st.sidebar.selectbox(
            "选择学科",
            ["全部", "货币金融学", "公司金融"]
        )

        # 数据概览
        if self.final_report:
            overall_stats = self.final_report.get('overall_statistics', {})
            graph_stats = self.final_report.get('graph_statistics', {})

            st.sidebar.markdown("### 📈 数据统计")
            st.sidebar.metric("处理文件数", overall_stats.get('total_files', 0))
            st.sidebar.metric("总幻灯片", overall_stats.get('total_slides', 0))
            st.sidebar.metric("图谱节点", graph_stats.get('nodes', 0))
            st.sidebar.metric("图谱边", graph_stats.get('edges', 0))

        elif self.knowledge_data:
            stats = self.knowledge_data.get('statistics', {})
            st.sidebar.markdown("### 📈 数据统计")
            st.sidebar.metric("处理文件数", stats.get('processed_files', 0))
            st.sidebar.metric("实体数量", stats.get('total_entities', 0))
            st.sidebar.metric("关系数量", stats.get('total_relations', 0))
            st.sidebar.metric("层次关系", stats.get('total_hierarchies', 0))

        st.sidebar.markdown("---")

        # 图谱设置
        st.sidebar.markdown("### ⚙️ 图谱设置")
        self.max_nodes = st.sidebar.slider("最大显示节点数", 10, 200, 50)
        self.show_labels = st.sidebar.checkbox("显示节点标签", True)
        self.filter_category = st.sidebar.selectbox(
            "筛选类别",
            ["全部", "货币概念", "利率概念", "公司概念", "投融资概念", "财务概念", "金融机构", "金融工具", "其他概念"]
        )

    def show_overview(self):
        """显示数据概览"""
        st.header("📊 数据概览")

        if self.final_report:
            # 使用新格式的报告
            overall_stats = self.final_report.get('overall_statistics', {})
            subject_stats = self.final_report.get('subject_statistics', {})
            graph_stats = self.final_report.get('graph_statistics', {})

            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("📁 总文件数", overall_stats.get('total_files', 0))
            with col2:
                st.metric("📄 总幻灯片", overall_stats.get('total_slides', 0))
            with col3:
                st.metric("🏷️ 图谱节点", graph_stats.get('nodes', 0))
            with col4:
                st.metric("🔗 图谱边", graph_stats.get('edges', 0))

            st.markdown("---")

            # 学科分布
            st.subheader("📚 学科分布")
            if subject_stats:
                subject_df = pd.DataFrame([
                    {"学科": subject, "文件数": stats.get('parsed_files', 0), "幻灯片数": stats.get('total_slides', 0)}
                    for subject, stats in subject_stats.items()
                ])

                fig = px.bar(
                    subject_df,
                    x='学科',
                    y=['文件数', '幻灯片数'],
                    title="各学科数据分布",
                    barmode='group'
                )
                st.plotly_chart(fig, use_container_width=True, key="subject_distribution_chart")

                st.dataframe(subject_df, use_container_width=True)

            # 边类型分布
            if graph_stats.get('edge_types'):
                st.subheader("🔗 关系类型分布")
                edges_df = pd.DataFrame(list(graph_stats['edge_types'].items()), columns=['关系类型', '数量'])

                fig = px.pie(
                    edges_df,
                    values='数量',
                    names='关系类型',
                    title="关系类型分布"
                )
                st.plotly_chart(fig, use_container_width=True, key="edge_types_pie_chart")

        elif self.knowledge_data:
            # 使用旧格式数据
            stats = self.knowledge_data.get('statistics', {})
            col1, col2, col3, col4 = st.columns(4)

            with col1:
                st.metric("📁 处理文件", stats.get('processed_files', 0))
            with col2:
                st.metric("🏷️ 实体总数", stats.get('total_entities', 0))
            with col3:
                st.metric("🔗 关系总数", stats.get('total_relations', 0))
            with col4:
                st.metric("🌳 层次关系", stats.get('total_hierarchies', 0))

            st.markdown("---")

            # 实体类别分布
            st.subheader("📊 实体类别分布")
            entity_categories = stats.get('entity_categories', {})

            if entity_categories:
                categories_df = pd.DataFrame(list(entity_categories.items()), columns=['类别', '数量'])

                fig = px.bar(
                    categories_df,
                    x='类别',
                    y='数量',
                    title="实体类别分布",
                    color='数量',
                    color_continuous_scale='viridis'
                )
                fig.update_xaxes(tickangle=45)
                st.plotly_chart(fig, use_container_width=True, key="entity_categories_chart")

                st.dataframe(categories_df, use_container_width=True)

        # 处理文件列表
        if self.final_report:
            st.subheader("📄 处理的学科")
            subject_stats = self.final_report.get('subject_statistics', {})
            for subject, stats in subject_stats.items():
                st.success(f"✅ {subject}: {stats.get('parsed_files', 0)} 文件, {stats.get('total_slides', 0)} 页")

    def show_knowledge_graph(self):
        """显示知识图谱"""
        st.header("🕸️ 知识图谱可视化")

        if not self.graph:
            st.warning("⚠️ 无图数据可显示")
            return

        # 使用PyVis创建交互式图谱
        st.subheader("🌐 交互式知识图谱")

        # 创建PyVis网络
        net = Network(height="600px", width="100%", bgcolor="#222222", font_color="white")

        # 筛选节点
        filtered_nodes = self._get_filtered_nodes()

        # 添加节点
        for node in filtered_nodes:
            node_data = self.graph.nodes[node]
            category = node_data.get('category', '未知')
            subject_areas = node_data.get('subject_areas', [])

            color = self._get_node_color(category)

            # 根据学科调整节点样式
            if self.selected_subject != "全部":
                if self.selected_subject not in subject_areas:
                    continue

            title = f"{node}\\n类别: {category}\\n学科: {', '.join(subject_areas)}\\n描述: {node_data.get('description', '')[:100]}..."

            net.add_node(
                node,
                label=node if self.show_labels else "",
                title=title,
                color=color,
                size=15 + self.graph.degree(node) * 2
            )

        # 添加边
        added_edges = set()
        for u, v, data in self.graph.edges(data=True):
            if u in filtered_nodes and v in filtered_nodes:
                edge_key = (u, v) if u < v else (v, u)
                if edge_key not in added_edges:
                    predicate = data.get('predicate', '关系')
                    net.add_edge(
                        u, v,
                        title=predicate,
                        label=predicate if self.show_labels else "",
                        color='lightgray',
                        width=2
                    )
                    added_edges.add(edge_key)

        # 设置物理引擎
        net.set_options("""
        {
          "physics": {
            "forceAtlas2Based": {
              "gravitationalConstant": -50,
              "centralGravity": 0.01,
              "springLength": 100,
              "springConstant": 0.08
            },
            "minVelocity": 0.75,
            "solver": "forceAtlas2Based"
          }
        }
        """)

        # 保存并显示
        graph_html_path = "unified_knowledge_graph.html"
        net.save_graph(graph_html_path)

        with open(graph_html_path, 'r', encoding='utf-8') as f:
            html_content = f.read()

        components.html(html_content, height=600, scrolling=True)

        # 图谱统计
        st.subheader("📊 图谱统计")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("节点数", len(filtered_nodes))
        with col2:
            st.metric("边数", len([e for e in self.graph.edges() if e[0] in filtered_nodes and e[1] in filtered_nodes]))
        with col3:
            st.metric("连通分量", nx.number_weakly_connected_components(self.graph.subgraph(filtered_nodes)))

    def show_concept_search(self):
        """显示概念查询"""
        st.header("🔍 概念查询")

        if not self.graph:
            st.warning("⚠️ 无图数据可查询")
            return

        # 搜索框
        col1, col2 = st.columns([3, 1])
        with col1:
            search_term = st.text_input("🔍 输入概念名称进行搜索", placeholder="例如：货币、利率、公司、融资")
        with col2:
            st.write("")
            st.write("")
            search_button = st.button("搜索", type="primary")

        if search_term and search_button:
            self._search_concept(search_term)

        # 显示热门概念
        st.subheader("🔥 热门概念")
        important_nodes = self.graph_builder.get_important_nodes(15)
        if important_nodes:
            for i, node_info in enumerate(important_nodes, 1):
                with st.expander(f"{i}. {node_info['node']} ({node_info['category']})"):
                    st.write(f"**得分**: {node_info['score']:.3f}")
                    st.write(f"**度数**: {node_info['degree']}")
                    st.write(f"**学科领域**: {', '.join(node_info.get('subject_areas', []))}")
                    st.write(f"**描述**: {node_info['description']}")

                    # 查找相关概念
                    related = self.graph_builder.find_related_concepts(node_info['node'])

                    if related['direct_relations']:
                        st.write("**直接关系**:")
                        for rel in related['direct_relations'][:5]:
                            st.write(f"  - {rel['concept']} ({rel['relation']})")

    def show_statistics(self):
        """显示统计分析"""
        st.header("📈 统计分析")

        if not self.graph:
            st.warning("⚠️ 无数据可分析")
            return

        # 基本图统计
        stats = self.graph_builder.get_graph_statistics()

        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("📊 总节点数", stats.total_nodes)
        with col2:
            st.metric("🔗 总边数", stats.total_edges)
        with col3:
            st.metric("🌐 连通分量", stats.connected_components)
        with col4:
            st.metric("📈 图密度", f"{stats.density:.4f}")

        st.markdown("---")

        # 度分布
        st.subheader("📊 节点度分布")
        degrees = [self.graph.degree(node) for node in self.graph.nodes()]

        fig = px.histogram(
            x=degrees,
            nbins=20,
            title="节点度分布",
            labels={'x': '度数', 'y': '节点数量'}
        )
        st.plotly_chart(fig, use_container_width=True, key="node_degree_histogram")

        # 边类型分布
        if stats.edge_types:
            st.subheader("🔗 关系类型分布")
            edges_df = pd.DataFrame(list(stats.edge_types.items()), columns=['关系类型', '数量'])

            fig = px.pie(
                edges_df,
                values='数量',
                names='关系类型',
                title="关系类型分布"
            )
            st.plotly_chart(fig, use_container_width=True, key="edge_types_pie_chart_stats")

            st.dataframe(edges_df, use_container_width=True)

    def show_subject_analysis(self):
        """显示学科分析"""
        st.header("🎓 学科分析")

        if not self.final_report:
            st.warning("⚠️ 需要最新数据格式，请重新运行数据处理脚本")
            return

        knowledge_analysis = self.final_report.get('knowledge_analysis', {})
        if not knowledge_analysis:
            st.warning("⚠️ 无学科分析数据")
            return

        # 学科分布统计
        subject_dist = knowledge_analysis.get('subject_distribution', {})
        if subject_dist:
            st.subheader("📚 学科概念分布")

            subjects_df = pd.DataFrame(list(subject_dist['subjects'].items()), columns=['学科', '概念数量'])

            fig = px.bar(
                subjects_df,
                x='学科',
                y='概念数量',
                title="各学科概念数量分布",
                color='概念数量',
                color_continuous_scale='viridis'
            )
            st.plotly_chart(fig, use_container_width=True, key="subject_concepts_chart")

            col1, col2 = st.columns(2)
            with col1:
                st.metric("📚 学科数量", subject_dist.get('total_subjects', 0))
            with col2:
                st.metric("🔗 跨学科概念", subject_dist.get('interdisciplinary_nodes', 0))

        # 知识簇分析
        clusters = knowledge_analysis.get('knowledge_clusters', [])
        if clusters:
            st.subheader("🔍 知识簇分析")

            cluster_data = []
            for i, cluster in enumerate(clusters[:10]):  # 显示前10个簇
                cluster_data.append({
                    '簇ID': f"簇{i+1}",
                    '大小': cluster['size'],
                    '密度': f"{cluster['density']:.4f}",
                    '主要类别': ', '.join(cluster['main_categories'][:2])
                })

            clusters_df = pd.DataFrame(cluster_data)
            st.dataframe(clusters_df, use_container_width=True)

            # 簇大小分布
            fig = px.bar(
                clusters_df,
                x='簇ID',
                y='大小',
                title="知识簇大小分布",
                color='大小',
                color_continuous_scale='viridis'
            )
            st.plotly_chart(fig, use_container_width=True, key="knowledge_clusters_chart")

        # 连通性分析
        connectivity = knowledge_analysis.get('connectivity_analysis', {})
        if connectivity:
            st.subheader("🌐 连通性分析")

            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("🔗 强连通分量", connectivity.get('strong_components', 0))
            with col2:
                st.metric("🌐 弱连通分量", connectivity.get('weak_components', 0))
            with col3:
                st.metric("📏 最大分量大小", connectivity.get('largest_component_size', 0))
            with col4:
                st.metric("🏝️ 孤立节点", connectivity.get('isolated_nodes', 0))

    def _get_filtered_nodes(self):
        """获取筛选后的节点"""
        nodes = list(self.graph.nodes())

        # 学科筛选
        if self.selected_subject != "全部":
            nodes = [
                node for node, data in self.graph.nodes(data=True)
                if self.selected_subject in data.get('subject_areas', [])
            ]

        # 类别筛选
        if self.filter_category != "全部":
            nodes = [
                node for node, data in self.graph.nodes(data=True)
                if data.get('category') == self.filter_category
            ]

        # 数量限制
        return nodes[:self.max_nodes]

    def _get_node_color(self, category):
        """根据类别获取节点颜色"""
        color_map = {
            "货币概念": "#FF6B6B",
            "利率概念": "#4ECDC4",
            "公司概念": "#45B7D1",
            "投融资概念": "#96CEB4",
            "财务概念": "#FECA57",
            "金融机构": "#FF9FF3",
            "金融工具": "#54A0FF",
            "其他概念": "#FFEAA7",
            "未知": "#DFE6E9"
        }
        return color_map.get(category, "#DFE6E9")

    def _search_concept(self, search_term):
        """搜索概念"""
        # 查找匹配的节点
        matching_nodes = [
            node for node in self.graph.nodes()
            if search_term.lower() in node.lower()
        ]

        if not matching_nodes:
            st.warning(f"⚠️ 未找到包含 '{search_term}' 的概念")
            return

        st.success(f"✅ 找到 {len(matching_nodes)} 个匹配概念")

        for node in matching_nodes:
            with st.expander(f"🏷️ {node}"):
                node_data = self.graph.nodes[node]
                st.write(f"**类别**: {node_data.get('category', '未知')}")
                st.write(f"**学科领域**: {', '.join(node_data.get('subject_areas', []))}")
                st.write(f"**描述**: {node_data.get('description', '无描述')}")
                st.write(f"**来源**: {', '.join(node_data.get('sources', []))}")
                st.write(f"**置信度**: {node_data.get('confidence', 0):.2f}")

                # 查找相关概念
                related = self.graph_builder.find_related_concepts(node)

                if related['direct_relations']:
                    st.write("**直接关系**:")
                    for rel in related['direct_relations'][:5]:
                        st.write(f"  - **{rel['concept']}** ({rel['relation']}) - 置信度: {rel['confidence']:.2f}")

                if related['hierarchical_relations']:
                    st.write("**层次关系**:")
                    for rel in related['hierarchical_relations'][:5]:
                        st.write(f"  - **{rel['concept']}** ({rel['relation']}) - 置信度: {rel['confidence']:.2f}")

                # 查找路径
                if st.button(f"查找 '{node}' 到其他概念的路径", key=f"path_{node}"):
                    target_nodes = list(self.graph.nodes())[:5]  # 限制数量
                    paths_found = 0
                    for target in target_nodes:
                        if target != node:
                            paths = self.graph_builder.find_concept_path(node, target)
                            if paths:
                                paths_found += 1
                                if paths_found <= 3:  # 只显示前3个
                                    st.write(f"  到 **{target}** 的路径: {' → '.join(paths[0])}")

                    if paths_found == 0:
                        st.write("  未找到路径")


def main():
    """主函数"""
    app = UnifiedKnowledgeGraphApp()
    app.run()


if __name__ == "__main__":
    main()