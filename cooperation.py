# -*- coding: gbk -*-
import pandas as pd
import numpy as np
import re
from collections import Counter, defaultdict
import matplotlib.pyplot as plt
import seaborn as sns
import networkx as nx
from itertools import combinations
import warnings
warnings.filterwarnings('ignore')

plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS']
plt.rcParams['axes.unicode_minus'] = False

class CollaborationAnalyzer:
    def __init__(self, file_path):
        """
        初始化协作分析器
        """
        try:
            self.df = pd.read_excel(file_path)
        except UnicodeDecodeError:
            try:
                self.df = pd.read_excel(file_path, encoding='gbk')
            except:
                self.df = pd.read_excel(file_path, encoding='latin-1')
        
        self.collaboration_stats = {}
        
    def preprocess_data(self):
        """
        数据预处理
        """
        print("正在预处理数据...")
        
        # 检查必要的列
        required_columns = ['title', 'publication_year', 'citation_final', '机构_大学', '机构_企业']
        missing_columns = [col for col in required_columns if col not in self.df.columns]
        if missing_columns:
            print(f"警告: 缺少列: {missing_columns}")
            return False
        
        # 数据清洗
        self.df['publication_year'] = pd.to_numeric(self.df['publication_year'], errors='coerce').fillna(0).astype(int)
        self.df['机构_大学'] = self.df['机构_大学'].fillna('')
        self.df['机构_企业'] = self.df['机构_企业'].fillna('')
        self.df['citation'] = pd.to_numeric(self.df['citation_final'], errors='coerce').fillna(0)
        
        print(f"数据总量: {len(self.df)} 篇论文")
        return True
    
    def extract_all_institutions(self, text):
        """
        提取所有机构信息，返回机构列表和对应的国家列表
        """
        if not text or pd.isna(text) or text == '':
            return [], []
            
        institutions = []
        countries = []
        
        try:
            pattern = r'([^|()]+)\s*\(([^)]+)\)'
            matches = re.findall(pattern, str(text))
            
            for institution, country in matches:
                institution = institution.strip()
                country = country.strip()
                if institution and country:
                    institutions.append(institution)
                    countries.append(country)
        except Exception as e:
            print(f"解析错误: {text}, 错误: {e}")
                
        return institutions, countries
    
    def analyze_collaboration_pairs(self):
        """
        分析协作对频率
        """
        print("\n正在分析协作对...")
       
        institution_pairs = Counter()
        country_pairs = Counter()
        university_industry_pairs = Counter()
        collaboration_type_stats = Counter()
        
        collaborative_papers = []
        single_institution_papers = []
        
        for idx, row in self.df.iterrows():
            
            uni_inst, uni_countries = self.extract_all_institutions(row['机构_大学'])
            comp_inst, comp_countries = self.extract_all_institutions(row['机构_企业'])
            
            all_institutions = uni_inst + comp_inst
            all_countries = uni_countries + comp_countries
            
            # 判断论文类型
            if len(all_institutions) > 1:
                # 协作论文
                collaborative_papers.append({
                    'title': row['title'],
                    'citation': row['citation_final'],
                    'institutions': all_institutions,
                    'countries': all_countries,
                    'year': row['publication_year']
                })
                
                # 统计机构协作对
                for inst1, inst2 in combinations(all_institutions, 2):
                    pair = tuple(sorted([inst1, inst2]))
                    institution_pairs[pair] += 1
                
                # 统计国家协作对
                for country1, country2 in combinations(set(all_countries), 2):
                    pair = tuple(sorted([country1, country2]))
                    country_pairs[pair] += 1
                
                # 统计校企协作
                has_university = len(uni_inst) > 0
                has_industry = len(comp_inst) > 0
                
                if has_university and has_industry:
                    collaboration_type_stats['university_industry'] += 1
                    # 统计具体的校企协作对
                    for uni_inst_item in uni_inst:
                        for comp_inst_item in comp_inst:
                            pair = tuple(sorted([uni_inst_item, comp_inst_item]))
                            university_industry_pairs[pair] += 1
                
                # 统计其他协作类型
                if len(set(all_countries)) > 1:
                    collaboration_type_stats['international'] += 1
                else:
                    collaboration_type_stats['domestic'] += 1
                    
            else:
                # 单一机构论文
                single_institution_papers.append({
                    'title': row['title'],
                    'citation': row['citation_final'],
                    'institution': all_institutions[0] if all_institutions else '',
                    'country': all_countries[0] if all_countries else '',
                    'year': row['publication_year']
                })
        
        self.collaboration_stats = {
            'institution_pairs': institution_pairs,
            'country_pairs': country_pairs,
            'university_industry_pairs': university_industry_pairs,
            'collaboration_types': collaboration_type_stats,
            'collaborative_papers': collaborative_papers,
            'single_institution_papers': single_institution_papers
        }
        
        return self.collaboration_stats
    
    def analyze_collaboration_impact(self):
        """
        分析协作对论文质量的影响
        """
        print("\n正在分析协作对论文质量的影响...")
        
        collab_papers = self.collaboration_stats['collaborative_papers']
        single_papers = self.collaboration_stats['single_institution_papers']
        
        # 计算平均被引量
        collab_citations = [paper['citation'] for paper in collab_papers]
        single_citations = [paper['citation'] for paper in single_papers]
        
        impact_stats = {
            'collaborative': {
                'count': len(collab_papers),
                'avg_citation': np.mean(collab_citations) if collab_citations else 0,
                'median_citation': np.median(collab_citations) if collab_citations else 0,
                'max_citation': max(collab_citations) if collab_citations else 0
            },
            'single_institution': {
                'count': len(single_papers),
                'avg_citation': np.mean(single_citations) if single_citations else 0,
                'median_citation': np.median(single_citations) if single_citations else 0,
                'max_citation': max(single_citations) if single_citations else 0
            }
        }
        
        # 分析不同协作类型的影响
        collaboration_type_impact = {}
        
        # 国际协作 vs 国内协作
        international_papers = [p for p in collab_papers if len(set(p['countries'])) > 1]
        domestic_papers = [p for p in collab_papers if len(set(p['countries'])) == 1]
        
        if international_papers:
            int_citations = [p['citation'] for p in international_papers]
            collaboration_type_impact['international'] = {
                'count': len(international_papers),
                'avg_citation': np.mean(int_citations)
            }
        
        if domestic_papers:
            dom_citations = [p['citation'] for p in domestic_papers]
            collaboration_type_impact['domestic'] = {
                'count': len(domestic_papers),
                'avg_citation': np.mean(dom_citations)
            }
        
        # 校企协作影响
        uni_ind_papers = []
        for paper in collab_papers:
          
            has_uni = any(any(inst in paper['institutions'] for inst in self.extract_all_institutions(uni_text)[0]) 
                         for uni_text in self.df['机构_大学'] if pd.notna(uni_text))
            has_ind = any(any(inst in paper['institutions'] for inst in self.extract_all_institutions(comp_text)[0]) 
                         for comp_text in self.df['机构_企业'] if pd.notna(comp_text))
            if has_uni and has_ind:
                uni_ind_papers.append(paper)
        
        if uni_ind_papers:
            uni_ind_citations = [p['citation'] for p in uni_ind_papers]
            collaboration_type_impact['university_industry'] = {
                'count': len(uni_ind_papers),
                'avg_citation': np.mean(uni_ind_citations)
            }
        
        impact_stats['collaboration_type_impact'] = collaboration_type_impact
        return impact_stats
    
    def get_top_collaboration_pairs(self, n=20, pair_type='institution'):
        """
        获取前N个协作对
        """
        if pair_type == 'institution':
            pairs = self.collaboration_stats['institution_pairs']
        elif pair_type == 'country':
            pairs = self.collaboration_stats['country_pairs']
        elif pair_type == 'university_industry':
            pairs = self.collaboration_stats['university_industry_pairs']
        else:
            return pd.DataFrame()
        
        top_pairs = pairs.most_common(n)
        result_data = []
        
        for (inst1, inst2), count in top_pairs:
            result_data.append({
                'Institution1': inst1,
                'Institution2': inst2,
                'Collaboration_Count': count
            })
        
        return pd.DataFrame(result_data)
    
    def create_collaboration_network(self, min_collaborations=2):
        """
        创建协作网络
        """
        print("\n正在构建协作网络...")
        
        G = nx.Graph()
        institution_pairs = self.collaboration_stats['institution_pairs']
        
        for (inst1, inst2), weight in institution_pairs.items():
            if weight >= min_collaborations:
                G.add_node(inst1)
                G.add_node(inst2)
                G.add_edge(inst1, inst2, weight=weight)
        
        # 计算网络指标
        network_stats = {
            'number_of_nodes': G.number_of_nodes(),
            'number_of_edges': G.number_of_edges(),
            'density': nx.density(G) if G.number_of_nodes() > 0 else 0,
            'average_clustering': nx.average_clustering(G) if G.number_of_nodes() > 0 else 0,
            'connected_components': nx.number_connected_components(G) if G.number_of_nodes() > 0 else 0
        }
        
        # 计算中心性指标
        if G.number_of_nodes() > 0:
            try:
                degree_centrality = nx.degree_centrality(G)
                betweenness_centrality = nx.betweenness_centrality(G)
                
                # 获取中心性最高的节点
                top_degree = sorted(degree_centrality.items(), key=lambda x: x[1], reverse=True)[:10]
                top_betweenness = sorted(betweenness_centrality.items(), key=lambda x: x[1], reverse=True)[:10]
                
                network_stats['top_degree_centrality'] = top_degree
                network_stats['top_betweenness_centrality'] = top_betweenness
            except:
                print("网络中心性计算出现警告，但分析继续...")
        
        return G, network_stats
    
    def visualize_collaboration_network(self, G, top_n=30):
        """
        可视化协作网络 - 修复版本
        """
        if G.number_of_nodes() == 0:
            print("没有足够的协作数据来构建网络")
            return
        
        print("\n生成协作网络可视化...")
        
        try:
            # 选择最重要的节点（基于度中心性）
            degrees = dict(G.degree())
            if not degrees:
                print("网络节点度为空")
                return
                
            top_nodes = sorted(degrees.items(), key=lambda x: x[1], reverse=True)[:top_n]
            top_node_names = [node for node, degree in top_nodes]
            
            # 创建子图
            H = G.subgraph(top_node_names)
            
            if H.number_of_nodes() == 0:
                print("子图节点数为空")
                return
            
            # 创建图形和子图布局
            fig, ax = plt.subplots(figsize=(15, 12))
            
            # 节点大小基于度中心性
            node_sizes = [degrees[node] * 100 for node in H.nodes()]
            
            # 节点颜色基于介数中心性
            try:
                betweenness = nx.betweenness_centrality(H)
                node_colors = [betweenness[node] for node in H.nodes()]
            except:
                node_colors = [0.5] * len(H.nodes())  # 默认颜色
            
            # 绘制网络
            pos = nx.spring_layout(H, k=1, iterations=50)
            
            # 绘制节点和边
            nodes = nx.draw_networkx_nodes(H, pos, node_size=node_sizes, 
                                          node_color=node_colors, cmap='viridis', 
                                          alpha=0.8, ax=ax)
            nx.draw_networkx_edges(H, pos, alpha=0.3, edge_color='gray', ax=ax)
            
            # 添加标签
            labels = {node: node for node in H.nodes()}
            nx.draw_networkx_labels(H, pos, labels, font_size=8, font_family='SimHei', ax=ax)
            
            plt.title('AI研究机构协作网络', fontsize=16)
            ax.axis('off')
            
            # 修复颜色条显示问题
            if nodes is not None:
                plt.colorbar(nodes, ax=ax, label='介数中心性')
            
            plt.tight_layout()
            plt.show()
            
        except Exception as e:
            print(f"网络可视化错误: {e}")
            # 备用简单可视化
            self.simple_network_visualization(G)
    
    def simple_network_visualization(self, G):
        """
        简单的网络可视化备用方案
        """
        try:
            plt.figure(figsize=(12, 8))
            pos = nx.spring_layout(G)
            nx.draw(G, pos, with_labels=True, node_size=50, font_size=6, 
                   alpha=0.7, edge_color='gray')
            plt.title('AI研究机构协作网络 (简化版)')
            plt.show()
        except Exception as e:
            print(f"简化版网络可视化也失败: {e}")
    
    def visualize_collaboration_comparison(self, impact_stats):
        """
        可视化协作影响力比较
        """
        print("\n生成协作影响力比较图...")
        
        try:
            # 协作 vs 非协作被引量比较
            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))
            
            # 柱状图比较
            categories = ['协作论文', '单一机构']
            avg_citations = [
                impact_stats['collaborative']['avg_citation'],
                impact_stats['single_institution']['avg_citation']
            ]
            
            bars = ax1.bar(categories, avg_citations, color=['skyblue', 'lightcoral'])
            ax1.set_ylabel('平均被引量')
            ax1.set_title('协作 vs 单一机构论文平均被引量')
            
            # 添加数值标签
            for bar, value in zip(bars, avg_citations):
                ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1, 
                        f'{value:.1f}', ha='center', va='bottom')
            
            # 不同类型协作的被引量
            if impact_stats['collaboration_type_impact']:
                collab_types = []
                collab_citations = []
                
                for collab_type, stats in impact_stats['collaboration_type_impact'].items():
                    if collab_type == 'international':
                        collab_types.append('国际协作')
                    elif collab_type == 'domestic':
                        collab_types.append('国内协作')
                    elif collab_type == 'university_industry':
                        collab_types.append('校企协作')
                    else:
                        collab_types.append(collab_type)
                    
                    collab_citations.append(stats['avg_citation'])
                
                bars2 = ax2.bar(collab_types, collab_citations, color=['gold', 'lightgreen', 'orange'])
                ax2.set_ylabel('平均被引量')
                ax2.set_title('不同类型协作的平均被引量')
                
                # 添加数值标签
                for bar, value in zip(bars2, collab_citations):
                    ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1, 
                            f'{value:.1f}', ha='center', va='bottom')
            
            plt.tight_layout()
            plt.show()
            
        except Exception as e:
            print(f"影响力比较可视化错误: {e}")
    
    def visualize_top_collaboration_pairs(self):
        """
        可视化热门协作对
        """
        print("\n生成热门协作对图表...")
        
        try:
            # 获取热门机构协作对
            top_institution_pairs = self.get_top_collaboration_pairs(15, 'institution')
            
            if not top_institution_pairs.empty:
                fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 10))
                
                # 机构协作对
                pair_labels = [f"{row['Institution1']}\n{row['Institution2']}" 
                             for _, row in top_institution_pairs.iterrows()]
                counts = top_institution_pairs['Collaboration_Count']
                
                ax1.barh(pair_labels, counts, color='lightblue')
                ax1.set_xlabel('协作次数')
                ax1.set_title('热门机构协作对 Top 15')
                ax1.invert_yaxis()
                
                # 国家协作对
                top_country_pairs = self.get_top_collaboration_pairs(10, 'country')
                if not top_country_pairs.empty:
                    country_labels = [f"{row['Institution1']}-{row['Institution2']}" 
                                    for _, row in top_country_pairs.iterrows()]
                    country_counts = top_country_pairs['Collaboration_Count']
                    
                    ax2.bar(country_labels, country_counts, color='lightgreen')
                    ax2.set_xlabel('国家对')
                    ax2.set_ylabel('协作次数')
                    ax2.set_title('热门国家协作对 Top 10')
                    plt.xticks(rotation=45)
                
                plt.tight_layout()
                plt.show()
                
        except Exception as e:
            print(f"协作对可视化错误: {e}")
    
    def generate_collaboration_report(self):
        """
        生成协作分析报告
        """
        print("\n" + "="*60)
        print("AI研究机构协作分析报告")
        print("="*60)
        
        # 基本统计
        total_papers = len(self.df)
        collaborative_papers = len(self.collaboration_stats['collaborative_papers'])
        collaboration_rate = collaborative_papers / total_papers * 100 if total_papers > 0 else 0
        
        print(f"\n1. 基本协作统计:")
        print(f"   总论文数: {total_papers}")
        print(f"   协作论文数: {collaborative_papers} ({collaboration_rate:.1f}%)")
        print(f"   单一机构论文数: {len(self.collaboration_stats['single_institution_papers'])}")
        
        # 协作类型统计
        print(f"\n2. 协作类型分布:")
        type_mapping = {
            'university_industry': '校企协作',
            'international': '国际协作', 
            'domestic': '国内协作'
        }
        
        for collab_type, count in self.collaboration_stats['collaboration_types'].items():
            type_name = type_mapping.get(collab_type, collab_type)
            print(f"   {type_name}: {count} 篇")
        
        # 影响力分析
        impact_stats = self.analyze_collaboration_impact()
        print(f"\n3. 协作对论文质量的影响:")
        print(f"   协作论文平均被引量: {impact_stats['collaborative']['avg_citation']:.1f}")
        print(f"   单一机构论文平均被引量: {impact_stats['single_institution']['avg_citation']:.1f}")
        
        if (impact_stats['single_institution']['avg_citation'] > 0 and 
            impact_stats['collaborative']['avg_citation'] > impact_stats['single_institution']['avg_citation']):
            improvement = (impact_stats['collaborative']['avg_citation'] / 
                          impact_stats['single_institution']['avg_citation'] - 1) * 100
            print(f"   协作论文被引量提升: +{improvement:.1f}%")
        
        # 不同类型协作的影响力
        print(f"\n4. 不同协作类型的影响力:")
        for collab_type, stats in impact_stats['collaboration_type_impact'].items():
            type_name = type_mapping.get(collab_type, collab_type)
            print(f"   {type_name}: {stats['count']} 篇, 平均被引: {stats['avg_citation']:.1f}")
        
        # 热门协作对
        print(f"\n5. 热门机构协作对前10:")
        top_institution_pairs = self.get_top_collaboration_pairs(10, 'institution')
        if not top_institution_pairs.empty:
            for idx, row in top_institution_pairs.iterrows():
                print(f"   {row['Institution1']} - {row['Institution2']}: {row['Collaboration_Count']} 次")
        else:
            print("   无机构协作对数据")
        
        print(f"\n6. 热门国家协作对前10:")
        top_country_pairs = self.get_top_collaboration_pairs(10, 'country')
        if not top_country_pairs.empty:
            for idx, row in top_country_pairs.iterrows():
                print(f"   {row['Institution1']} - {row['Institution2']}: {row['Collaboration_Count']} 次")
        else:
            print("   无国家协作对数据")
        
        # 网络分析
        G, network_stats = self.create_collaboration_network()
        print(f"\n7. 协作网络特征:")
        print(f"   网络节点数: {network_stats['number_of_nodes']}")
        print(f"   网络边数: {network_stats['number_of_edges']}")
        print(f"   网络密度: {network_stats['density']:.3f}")
        print(f"   连通分量: {network_stats['connected_components']}")
        
        if 'top_degree_centrality' in network_stats:
            print(f"\n8. 网络中心节点 (度中心性前5):")
            for node, centrality in network_stats['top_degree_centrality'][:5]:
                print(f"   {node}: {centrality:.3f}")

def main_collaboration_analysis():
    """
    主协作分析函数
    """
    file_path = "data.xlsx"
    
    try:
        # 初始化分析器
        analyzer = CollaborationAnalyzer(file_path)
        
        # 数据预处理
        if not analyzer.preprocess_data():
            return
        
        # 分析协作对
        collaboration_stats = analyzer.analyze_collaboration_pairs()
        
        # 生成分析报告
        analyzer.generate_collaboration_report()
        
        # 可视化
        impact_stats = analyzer.analyze_collaboration_impact()
        analyzer.visualize_collaboration_comparison(impact_stats)
        analyzer.visualize_top_collaboration_pairs()
        
        G, network_stats = analyzer.create_collaboration_network()
        analyzer.visualize_collaboration_network(G)
        
        # 保存结果
        try:
            with pd.ExcelWriter('collaboration_analysis_results.xlsx') as writer:
                # 保存各种协作对排名
                for pair_type in ['institution', 'country', 'university_industry']:
                    df = analyzer.get_top_collaboration_pairs(50, pair_type)
                    if not df.empty:
                        sheet_name = f'{pair_type}_collaborations'
                        df.to_excel(writer, sheet_name=sheet_name, index=False)
            
            print("\n协作分析完成！结果已保存到 'collaboration_analysis_results.xlsx'")
            
        except Exception as e:
            print(f"保存文件时出错: {e}")
        
    except Exception as e:
        print(f"协作分析过程中出现错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main_collaboration_analysis()