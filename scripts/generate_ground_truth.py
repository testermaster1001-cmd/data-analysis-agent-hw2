"""Independent pandas reference calculations, not Agent tools or LLMs."""
from pathlib import Path
import json
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]

def cases():
    s=pd.read_csv(ROOT/'data/sample_sales.csv')
    missing=pd.read_csv(ROOT/'data/sample_missing.csv')
    cats=s.groupby('Category')['Revenue'].sum().sort_values(ascending=False)
    high, low=cats.index[0],cats.index[-1]
    high_rows=s[s.Category==high]; low_rows=s[s.Category==low]
    hi_reg=high_rows.groupby('Region')['Revenue'].sum().idxmax()
    def item(label,value,terms=(),tol=0):
        return {'label':label,'value':float(value),'terms':list(terms),'tolerance':tol}
    def case(i,q,checks,ds='sample_sales.csv'):
        return {'id':f'T{i:02d}','dataset':ds,'question':q,'checks':checks}
    return [
      case(1,'請計算 Revenue 欄位的平均值。',[item('平均營收',s.Revenue.mean(),tol=.01)]),
      case(2,'請計算所有訂單的總營收。',[item('總營收',s.Revenue.sum())]),
      case(3,'請找出 Revenue 欄位的最高單筆數值。',[item('最大營收',s.Revenue.max())]),
      case(4,'請列出每個 Category 的總營收。',[item(f'{cat} 總營收',val,[cat]) for cat,val in cats.items()]),
      case(5,'請找出總營收最高的兩個商品類別，依營收由高到低列出類別與金額。',[item(f'排名 {i+1}: {cat}',val,[cat]) for i,(cat,val) in enumerate(cats.head(2).items())]),
      case(6,'請計算 Tech 類別在 North 地區的總營收。',[item('Tech / North 總營收',s.loc[(s.Category=='Tech')&(s.Region=='North'),'Revenue'].sum())]),
      case(7,'找出總營收最高的商品類別及其總營收，並找出該類別營收最高的地區及其總營收。',[item('最高類別',cats[high],[high]),item('該類別最高地區',high_rows.loc[high_rows.Region==hi_reg,'Revenue'].sum(),[hi_reg])]),
      # Explicit tie handling: minimum regional revenue can have ties. Use maximum instead.
      case(8,'找出總營收最低的商品類別及其總營收，並列出該類別營收最高的地區及金額。',[item('最低類別',cats[low],[low]),item('該類別最高地區',low_rows.groupby('Region')['Revenue'].sum().max(),[low_rows.groupby('Region')['Revenue'].sum().idxmax()])]),
      case(9,'找出總營收最高的商品類別及其總營收，並計算該類別的平均營收與總銷量。',[item('最高類別',cats[high],[high]),item('該類別平均營收',high_rows.Revenue.mean(),tol=.01),item('該類別總銷量',high_rows.Quantity.sum())]),
      case(10,'請忽略 Revenue 的缺失值，計算有效營收的平均值及有效資料筆數。',[item('平均營收',missing.Revenue.mean(),tol=.01),item('有效筆數',missing.Revenue.count())], 'sample_missing.csv'),
    ]

if __name__=='__main__':
    path=ROOT/'data/test_cases.json'
    path.write_text(json.dumps(cases(),ensure_ascii=False,indent=2),encoding='utf-8')
    print(path)
