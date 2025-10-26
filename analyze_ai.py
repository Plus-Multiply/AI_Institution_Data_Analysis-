# -*- coding: gbk -*-
	

import pandas as pd
import numpy as np
import re
from collections import defaultdict
import os
import sys

if sys.version_info[0] < 3:
    reload(sys)
    sys.setdefaultencoding('utf-8')

def debug_environment():
    
    print("Python version:", sys.version)
    print("Current directory:", os.getcwd())
    print("Files in directory:")
    for f in os.listdir('.'):
        if f.endswith(('.py', '.xlsx', '.xls')):
            print(f"  - {f}")

def safe_read_excel_advanced(file_path):
   
    print(f"Attempting to read: {file_path}")
    
    # 检查文件存在
    if not os.path.exists(file_path):
        print(f"File does not exist: {file_path}")
        return None
    
    # 检查文件大小
    file_size = os.path.getsize(file_path)
    print(f"File size: {file_size} bytes")
    
    # 尝试方法和引擎
    methods = [
        {'engine': 'openpyxl'},
        {'engine': 'xlrd'},
        {'engine': 'openpyxl', 'dtype': str},
    ]
    
    for method in methods:
        try:
            print(f"Trying method: {method}")
            df = pd.read_excel(file_path, **method)
            print(f"Success with method: {method}")
            return df
        except Exception as e:
            print(f"Failed with {method}: {e}")
            continue
    
 
    try:
        print("Trying binary read method...")
        with open(file_path, 'rb') as f:
           
            header = f.read(8)
            print(f"File header: {header}")
        
        df = pd.read_excel(file_path, engine='openpyxl')
        return df
    except Exception as e:
        print(f"Binary read also failed: {e}")
        return None

def find_excel_files():
  
    excel_files = []
    for f in os.listdir('.'):
        if f.lower().endswith(('.xlsx', '.xls')):
            excel_files.append(f)
    
    return excel_files

def simple_analysis():
  
    print("AI Research Analysis")
    
    # 调试信息
    debug_environment()
    
    # 查找Excel文件
    excel_files = find_excel_files()
    
    if not excel_files:
        print("No Excel files found in current directory.")
        print("Please ensure your Excel file is in the same folder as this script.")
        return None
    
    print(f"\nFound {len(excel_files)} Excel file(s):")
    for i, f in enumerate(excel_files, 1):
        print(f"{i}. {f}")
    
    # 选择文件
    if len(excel_files) == 1:
        selected_file = excel_files[0]
    else:
        try:
            choice = int(input("Select file number: ")) - 1
            selected_file = excel_files[choice]
        except:
            selected_file = excel_files[0]
    
    print(f"Selected file: {selected_file}")
    
    # 读取数据
    df = safe_read_excel_advanced(selected_file)
    if df is None:
        print("Failed to read Excel file.")
        return None
    
    print(f"Successfully loaded data: {df.shape[0]} rows, {df.shape[1]} columns")
    print("Columns:", df.columns.tolist())
    
    # 检查必要列
    required_cols = []
    possible_cols = {
        'university': ['机构_大学', '大学机构', '机构', 'University', 'Institution'],
        'enterprise': ['机构_企业', '企业机构', '研究所', 'Enterprise', 'Research Institute'],
        'citations': ['被引用次数', '引用次数', 'Citations', 'citation_final'],
        'date': ['发布时间', '发表时间', '时间', 'Date', 'publication_year']
    }
    
    # 查找实际列名
    actual_columns = {}
    available_columns = df.columns.tolist()
    
    for col_type, possible_names in possible_cols.items():
        found = False
        for name in possible_names:
            if name in available_columns:
                actual_columns[col_type] = name
                found = True
                break
        if not found:
            print(f"Warning: No column found for {col_type}")
            print(f"Available columns: {available_columns}")
            return None
    
    print("Found required columns:")
    for col_type, col_name in actual_columns.items():
        print(f"  {col_type}: {col_name}")
    
    # 数据处理
    df_clean = df.copy()
    
    # 处理时间列
    date_col = actual_columns['date']
    df_clean['Year'] = pd.to_datetime(df_clean[date_col], errors='coerce').dt.year
    df_clean['Year'] = df_clean['Year'].fillna(0).astype(int)
    
    # 处理引用列
    cite_col = actual_columns['citations']
    df_clean['Citations'] = pd.to_numeric(df_clean[cite_col], errors='coerce').fillna(0)
    
    # 分析数据
    country_data = defaultdict(lambda: {'papers': 0.0, 'citations': 0.0})
    institution_data = defaultdict(lambda: {'papers': 0.0, 'citations': 0.0, 'country': ''})
    
    total_papers = 0
    
    def extract_orgs(text):
      
        if pd.isna(text):
            return []
        try:
            text_str = str(text)
            pattern = r'([^|(]+)\s*\(([^)]+)\)'
            matches = re.findall(pattern, text_str)
            return [(m[0].strip(), m[1].strip()) for m in matches]
        except:
            return []
    
    # 处理每行数据
    for idx, row in df_clean.iterrows():
        uni_col = actual_columns['university']
        ent_col = actual_columns['enterprise']
        
        uni_orgs = extract_orgs(row[uni_col])
        ent_orgs = extract_orgs(row[ent_col])
        all_orgs = uni_orgs + ent_orgs
        
        if not all_orgs:
            continue
            
        total_papers += 1
        citations = row['Citations']
        
        weight = 1.0 / len(all_orgs)
        cite_weight = citations * weight
        
        for inst, country in all_orgs:
            country_data[country]['papers'] += weight
            country_data[country]['citations'] += cite_weight
            
            institution_data[inst]['papers'] += weight
            institution_data[inst]['citations'] += cite_weight
            institution_data[inst]['country'] = country
    
    print(f"\nAnalysis completed:")
    print(f"- Processed {total_papers} papers")
    print(f"- Found {len(country_data)} countries")
    print(f"- Found {len(institution_data)} institutions")
    
    return {
        'countries': dict(country_data),
        'institutions': dict(institution_data),
        'dataframe': df_clean
    }

def display_results_simple(results):
   
    if not results:
        return
    
    countries = results['countries']
    
    print("\n" + "="*70)
    print("COUNTRY RANKING BY RESEARCH OUTPUT")
    print("="*70)
    print("Rank Country            Papers   Citations  Avg_Citations")
    print("-"*70)
    
    sorted_countries = sorted(countries.items(), key=lambda x: x[1]['papers'], reverse=True)
    
    for i, (country, data) in enumerate(sorted_countries[:25], 1):
        avg_cite = data['citations'] / data['papers'] if data['papers'] > 0 else 0
        print(f"{i:2d}.  {country:15} {data['papers']:8.2f} {data['citations']:10.1f} {avg_cite:12.1f}")
    
    # 保存结果
    save_simple_results(results)

def save_simple_results(results):
  
    try:
        # 国家数据
        country_list = []
        for country, data in results['countries'].items():
            avg_cite = data['citations'] / data['papers'] if data['papers'] > 0 else 0
            country_list.append({
                'Country': country,
                'Weighted_Papers': data['papers'],
                'Weighted_Citations': data['citations'],
                'Average_Citations': avg_cite
            })
        
        country_df = pd.DataFrame(country_list)
        country_df = country_df.sort_values('Weighted_Papers', ascending=False)
        
       
        country_df.to_csv('country_results.csv', index=False, encoding='utf-8')
        
        print(f"\nResults saved to: country_results.csv")
        print(f"Top 5 countries by paper count:")
        for i, row in country_df.head().iterrows():
            print(f"  {row['Country']}: {row['Weighted_Papers']:.1f} papers")
            
    except Exception as e:
        print(f"Error saving results: {e}")

if __name__ == "__main__":
    try:
        results = simple_analysis()
        if results:
            display_results_simple(results)
        else:
            print("Analysis failed. Please check your Excel file.")
    except Exception as e:
        print(f"Unexpected error: {e}")
        import traceback
        traceback.print_exc()