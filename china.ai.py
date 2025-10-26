# -*- coding: gbk -*-
import pandas as pd
import numpy as np
import re
from collections import Counter, defaultdict
import matplotlib.pyplot as plt
import seaborn as sns
import warnings
warnings.filterwarnings('ignore')

plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS']
plt.rcParams['axes.unicode_minus'] = False

class ChinaAIAnalyzer:
    def __init__(self, file_path):
        """
        初始化中国AI研究分析器
        """
        try:
            self.df = pd.read_excel(file_path)
        except UnicodeDecodeError:
            try:
                self.df = pd.read_excel(file_path, encoding='gbk')
            except:
                self.df = pd.read_excel(file_path, encoding='latin-1')
        
        self.china_stats = {}
        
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
        self.df['publication_year'] = pd.to_numeric(self.df['publication_year'], errors='coerce')
        self.df = self.df[self.df['publication_year'] >= 2000]  # 过滤有效年份
        self.df['publication_year'] = self.df['publication_year'].astype(int)
        
        self.df['机构_大学'] = self.df['机构_大学'].fillna('')
        self.df['机构_企业'] = self.df['机构_企业'].fillna('')
        self.df['citation'] = pd.to_numeric(self.df['citation_final'], errors='coerce').fillna(0)
        
        print(f"数据总量: {len(self.df)} 篇论文")
        print(f"时间范围: {self.df['publication_year'].min()} - {self.df['publication_year'].max()}")
        return True
    
    def extract_countries_from_paper(self, row):
        """
        从单篇论文中提取所有国家
        """
        countries = []
        
        def extract_countries(text):
            if not text or pd.isna(text) or text == '':
                return []
            pattern = r'\(([^)]+)\)'
            return re.findall(pattern, str(text))
        
        # 从大学和企业机构提取国家
        uni_countries = extract_countries(row['机构_大学'])
        comp_countries = extract_countries(row['机构_企业'])
        
        countries = list(set(uni_countries + comp_countries))  # 去重
        return countries
    
    def analyze_china_trends(self):
        """
        分析中国AI研究趋势
        """
        print("\n正在分析中国AI研究趋势...")
        
        # 主要国家列表（用于对比）
        major_countries = ['中国', '美国', '英国', '德国', '加拿大', '法国', '日本', '韩国', '澳大利亚', '瑞士']
        
        # 年度统计
        yearly_stats = defaultdict(lambda: defaultdict(int))
        china_yearly = defaultdict(lambda: {'papers': 0, 'citations': 0, 'collaborative': 0})
        
        for idx, row in self.df.iterrows():
            year = row['publication_year']
            citation = row['citation']
            countries = self.extract_countries_from_paper(row)
            
            # 统计每个国家的论文
            for country in countries:
                if country in major_countries:
                    yearly_stats[year][country] += 1
            
            # 专门统计中国
            if '中国' in countries:
                china_yearly[year]['papers'] += 1
                china_yearly[year]['citations'] += citation
                
                # 判断是否为协作论文
                if len(countries) > 1:
                    china_yearly[year]['collaborative'] += 1
        
        # 转换为DataFrame
        years = sorted(yearly_stats.keys())
        
        # 中国详细趋势
        china_trend_data = []
        for year in years:
            total_papers_year = sum(yearly_stats[year].values())
            china_papers = china_yearly[year]['papers']
            china_share = (china_papers / total_papers_year * 100) if total_papers_year > 0 else 0
            
            china_trend_data.append({
                'Year': year,
                'China_Papers': china_papers,
                'China_Share_Percent': china_share,
                'China_Citations': china_yearly[year]['citations'],
                'China_Collaborative_Papers': china_yearly[year]['collaborative'],
                'China_Collaboration_Rate': (china_yearly[year]['collaborative'] / china_papers * 100) if china_papers > 0 else 0,
                'Total_Papers_Year': total_papers_year
            })
        
        china_trend_df = pd.DataFrame(china_trend_data)
        
        # 主要国家对比数据
        country_comparison_data = []
        for year in years:
            for country in major_countries:
                if country in yearly_stats[year]:
                    country_comparison_data.append({
                        'Year': year,
                        'Country': country,
                        'Papers': yearly_stats[year][country]
                    })
        
        country_comparison_df = pd.DataFrame(country_comparison_data)
        
        self.china_stats = {
            'china_trend': china_trend_df,
            'country_comparison': country_comparison_df,
            'yearly_stats': yearly_stats
        }
        
        return self.china_stats
    
    def analyze_china_international_collaboration(self):
        """
        分析中国国际协作模式
        """
        print("\n正在分析中国国际协作模式...")
        
        china_collaboration_partners = Counter()
        china_international_papers = []
        
        for idx, row in self.df.iterrows():
            countries = self.extract_countries_from_paper(row)
            
            if '中国' in countries and len(countries) > 1:
                # 国际协作论文
                china_international_papers.append({
                    'title': row['title'],
                    'year': row['publication_year'],
                    'citation': row['citation'],
                    'partner_countries': [c for c in countries if c != '中国']
                })
                
                # 统计合作伙伴
                for country in countries:
                    if country != '中国':
                        china_collaboration_partners[country] += 1
        
        # 中国主要协作机构分析
        china_institution_collaboration = Counter()
        
        for idx, row in self.df.iterrows():
            countries = self.extract_countries_from_paper(row)
            
            if '中国' in countries:
                # 提取中国机构
                def extract_china_institutions(text):
                    if not text or pd.isna(text):
                        return []
                    institutions = []
                    pattern = r'([^|()]+)\s*\(中国\)'
                    matches = re.findall(pattern, str(text))
                    for institution in matches:
                        institutions.append(institution.strip())
                    return institutions
                
                china_inst_uni = extract_china_institutions(row['机构_大学'])
                china_inst_comp = extract_china_institutions(row['机构_企业'])
                china_institutions = china_inst_uni + china_inst_comp
                
                # 统计机构协作
                if len(china_institutions) > 0 and len(countries) > 1:
                    for inst in china_institutions:
                        china_institution_collaboration[inst] += 1
        
        return {
            'collaboration_partners': china_collaboration_partners,
            'international_papers': china_international_papers,
            'institution_collaboration': china_institution_collaboration
        }
    
    def analyze_china_impact(self):
        """
        分析中国论文影响力
        """
        print("\n正在分析中国论文影响力...")
        
        china_papers = []
        other_major_papers = []
        
        for idx, row in self.df.iterrows():
            countries = self.extract_countries_from_paper(row)
            paper_data = {
                'citation': row['citation'],
                'year': row['publication_year'],
                'countries': countries
            }
            
            if '中国' in countries:
                china_papers.append(paper_data)
            elif any(c in ['美国', '英国', '德国', '加拿大'] for c in countries):
                other_major_papers.append(paper_data)
        
        # 计算影响力指标
        china_citations = [p['citation'] for p in china_papers]
        other_citations = [p['citation'] for p in other_major_papers]
        
        impact_stats = {
            'china': {
                'total_papers': len(china_papers),
                'avg_citation': np.mean(china_citations) if china_citations else 0,
                'median_citation': np.median(china_citations) if china_citations else 0,
                'high_citation_papers': len([c for c in china_citations if c > np.percentile(china_citations, 90)]) if china_citations else 0
            },
            'other_major': {
                'total_papers': len(other_major_papers),
                'avg_citation': np.mean(other_citations) if other_citations else 0,
                'median_citation': np.median(other_citations) if other_citations else 0,
                'high_citation_papers': len([c for c in other_citations if c > np.percentile(other_citations, 90)]) if other_citations else 0
            }
        }
        
        return impact_stats
    
    def visualize_china_trends(self):
        """
        可视化中国AI研究趋势
        """
        print("\n生成中国AI研究趋势可视化...")
        
        china_trend = self.china_stats['china_trend']
        country_comparison = self.china_stats['country_comparison']
        
        # 创建多个子图
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        fig.suptitle('中国在AI前沿研究中的表现分析', fontsize=16, fontweight='bold')
        
        # 1. 中国论文数量年度趋势
        ax1 = axes[0, 0]
        ax1.plot(china_trend['Year'], china_trend['China_Papers'], 
                marker='o', linewidth=2, markersize=6, color='red', label='中国论文数量')
        ax1.set_xlabel('年份')
        ax1.set_ylabel('论文数量')
        ax1.set_title('中国AI论文数量年度趋势')
        ax1.grid(True, alpha=0.3)
        ax1.legend()
        
        # 2. 中国论文占比年度趋势
        ax2 = axes[0, 1]
        ax2.plot(china_trend['Year'], china_trend['China_Share_Percent'], 
                marker='s', linewidth=2, markersize=6, color='blue', label='中国论文占比')
        ax2.set_xlabel('年份')
        ax2.set_ylabel('占比 (%)')
        ax2.set_title('中国AI论文在全球占比趋势')
        ax2.grid(True, alpha=0.3)
        ax2.legend()
        
        # 3. 主要国家对比（最近3年）
        ax3 = axes[1, 0]
        recent_years = sorted(china_trend['Year'].unique())[-3:]
        recent_data = country_comparison[country_comparison['Year'].isin(recent_years)]
        
        # 计算每个国家最近3年的总论文数
        country_totals = recent_data.groupby('Country')['Papers'].sum().sort_values(ascending=False)
        
        top_countries = country_totals.head(8)  # 取前8个国家
        bars = ax3.bar(range(len(top_countries)), top_countries.values, 
                      color=['red' if country == '中国' else 'skyblue' for country in top_countries.index])
        ax3.set_xlabel('国家')
        ax3.set_ylabel('论文数量 (最近3年总和)')
        ax3.set_title('主要国家AI论文数量对比 (最近3年)')
        ax3.set_xticks(range(len(top_countries)))
        ax3.set_xticklabels(top_countries.index, rotation=45)
        
        # 4. 中国协作率趋势
        ax4 = axes[1, 1]
        ax4.plot(china_trend['Year'], china_trend['China_Collaboration_Rate'], 
                marker='^', linewidth=2, markersize=6, color='green', label='中国协作论文占比')
        ax4.set_xlabel('年份')
        ax4.set_ylabel('协作论文占比 (%)')
        ax4.set_title('中国AI国际协作率趋势')
        ax4.grid(True, alpha=0.3)
        ax4.legend()
        
        plt.tight_layout()
        plt.show()
    
    def visualize_china_collaboration_network(self):
        """
        可视化中国国际合作网络
        """
        print("\n生成中国国际合作网络可视化...")
        
        collaboration_data = self.analyze_china_international_collaboration()
        partners = collaboration_data['collaboration_partners']
        
        if not partners:
            print("没有找到中国的国际合作数据")
            return
        
        # 取前15个合作伙伴
        top_partners = partners.most_common(15)
        
        plt.figure(figsize=(12, 8))
        
        countries = [partner[0] for partner in top_partners]
        counts = [partner[1] for partner in top_partners]
        
        bars = plt.barh(countries, counts, color='lightcoral')
        plt.xlabel('合作论文数量')
        plt.title('中国在AI研究中的主要国际合作国家')
        plt.gca().invert_yaxis()
        
        # 添加数值标签
        for bar, count in zip(bars, counts):
            plt.text(bar.get_width() + 0.1, bar.get_y() + bar.get_height()/2, 
                    f'{count}', ha='left', va='center')
        
        plt.tight_layout()
        plt.show()
    
    def visualize_china_impact_comparison(self):
        """
        可视化中国论文影响力对比
        """
        print("\n生成中国论文影响力对比可视化...")
        
        impact_stats = self.analyze_china_impact()
        
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
        
        # 平均被引量对比
        categories = ['中国', '其他主要国家']
        avg_citations = [
            impact_stats['china']['avg_citation'],
            impact_stats['other_major']['avg_citation']
        ]
        
        bars1 = ax1.bar(categories, avg_citations, color=['red', 'blue'], alpha=0.7)
        ax1.set_ylabel('平均被引量')
        ax1.set_title('中国 vs 其他主要国家平均被引量对比')
        
        # 添加数值标签
        for bar, value in zip(bars1, avg_citations):
            ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1, 
                    f'{value:.1f}', ha='center', va='bottom')
        
        # 高被引论文比例对比
        china_high_cite_rate = (impact_stats['china']['high_citation_papers'] / 
                               impact_stats['china']['total_papers'] * 100) if impact_stats['china']['total_papers'] > 0 else 0
        other_high_cite_rate = (impact_stats['other_major']['high_citation_papers'] / 
                               impact_stats['other_major']['total_papers'] * 100) if impact_stats['other_major']['total_papers'] > 0 else 0
        
        high_cite_rates = [china_high_cite_rate, other_high_cite_rate]
        
        bars2 = ax2.bar(categories, high_cite_rates, color=['red', 'blue'], alpha=0.7)
        ax2.set_ylabel('高被引论文比例 (%)')
        ax2.set_title('高被引论文比例对比 (前10%)')
        
        # 添加数值标签
        for bar, value in zip(bars2, high_cite_rates):
            ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1, 
                    f'{value:.1f}%', ha='center', va='bottom')
        
        plt.tight_layout()
        plt.show()
    
    def generate_china_analysis_report(self):
        """
        生成中国AI研究分析报告
        """
        print("\n" + "="*70)
        print("中国在AI前沿研究中的表现分析报告")
        print("="*70)
        
        china_trend = self.china_stats['china_trend']
        collaboration_data = self.analyze_china_international_collaboration()
        impact_stats = self.analyze_china_impact()
        
        # 总体趋势
        first_year = china_trend['Year'].min()
        last_year = china_trend['Year'].max()
        
        first_year_papers = china_trend[china_trend['Year'] == first_year]['China_Papers'].iloc[0]
        last_year_papers = china_trend[china_trend['Year'] == last_year]['China_Papers'].iloc[0]
        
        growth_rate = (last_year_papers / first_year_papers - 1) * 100 if first_year_papers > 0 else 0
        
        print(f"\n1. 总体发展趋势 ({first_year}-{last_year}):")
        print(f"   • 论文数量: {first_year_papers}篇 → {last_year_papers}篇")
        print(f"   • 增长率: {growth_rate:+.1f}%")
        print(f"   • 总论文数: {china_trend['China_Papers'].sum()}篇")
        
        # 国际地位
        recent_share = china_trend[china_trend['Year'] == last_year]['China_Share_Percent'].iloc[0]
        print(f"\n2. 国际地位:")
        print(f"   • 最近年份全球占比: {recent_share:.1f}%")
        
        # 协作分析
        total_china_papers = china_trend['China_Papers'].sum()
        total_collaborative = china_trend['China_Collaborative_Papers'].sum()
        collaboration_rate = (total_collaborative / total_china_papers * 100) if total_china_papers > 0 else 0
        
        print(f"\n3. 国际合作分析:")
        print(f"   • 国际协作论文: {total_collaborative}篇")
        print(f"   • 国际协作率: {collaboration_rate:.1f}%")
        
        # 主要合作伙伴
        top_partners = collaboration_data['collaboration_partners'].most_common(5)
        print(f"   • 主要合作伙伴:")
        for country, count in top_partners:
            print(f"     - {country}: {count}次合作")
        
        # 影响力分析
        print(f"\n4. 研究影响力:")
        print(f"   • 平均被引量: {impact_stats['china']['avg_citation']:.1f}")
        print(f"   • 与其他主要国家对比: {impact_stats['china']['avg_citation']:.1f} vs {impact_stats['other_major']['avg_citation']:.1f}")
        
        if impact_stats['china']['avg_citation'] > impact_stats['other_major']['avg_citation']:
            advantage = (impact_stats['china']['avg_citation'] / impact_stats['other_major']['avg_citation'] - 1) * 100
            print(f"   • 影响力优势: +{advantage:.1f}%")
        else:
            gap = (impact_stats['other_major']['avg_citation'] / impact_stats['china']['avg_citation'] - 1) * 100
            print(f"   • 影响力差距: -{gap:.1f}%")
        
        # 年度亮点
        print(f"\n5. 年度亮点:")
        max_papers_year = china_trend.loc[china_trend['China_Papers'].idxmax()]
        max_share_year = china_trend.loc[china_trend['China_Share_Percent'].idxmax()]
        max_collab_year = china_trend.loc[china_trend['China_Collaboration_Rate'].idxmax()]
        
        print(f"   • 论文数量峰值: {max_papers_year['China_Papers']}篇 ({max_papers_year['Year']}年)")
        print(f"   • 全球占比峰值: {max_papers_year['China_Share_Percent']:.1f}% ({max_share_year['Year']}年)")
        print(f"   • 协作率峰值: {max_collab_year['China_Collaboration_Rate']:.1f}% ({max_collab_year['Year']}年)")

def main_china_analysis():
    """
    主分析函数 - 中国AI研究专题
    """
    file_path = "data.xlsx"
    
    try:
        # 初始化分析器
        analyzer = ChinaAIAnalyzer(file_path)
        
        # 数据预处理
        if not analyzer.preprocess_data():
            return
        
        # 分析中国趋势
        china_stats = analyzer.analyze_china_trends()
        
        # 生成分析报告
        analyzer.generate_china_analysis_report()
        
        # 可视化
        analyzer.visualize_china_trends()
        analyzer.visualize_china_collaboration_network()
        analyzer.visualize_china_impact_comparison()
        
        # 保存详细数据
        with pd.ExcelWriter('china_ai_analysis.xlsx') as writer:
            analyzer.china_stats['china_trend'].to_excel(writer, sheet_name='中国趋势', index=False)
            analyzer.china_stats['country_comparison'].to_excel(writer, sheet_name='国家对比', index=False)
            
            # 保存协作数据
            collaboration_data = analyzer.analyze_china_international_collaboration()
            partners_df = pd.DataFrame(
                collaboration_data['collaboration_partners'].most_common(20),
                columns=['Country', 'Collaboration_Count']
            )
            partners_df.to_excel(writer, sheet_name='中国合作伙伴', index=False)
        
        print("\n中国AI研究分析完成！详细数据已保存到 'china_ai_analysis.xlsx'")
        
    except Exception as e:
        print(f"分析过程中出现错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main_china_analysis()
