# シナリオ別 出生数・経済効果の試算（説明用。予測ではない）
# 使い方: python marriage.py （①の値を作る）→ python births.py
import openpyxl, sys
sys.stdout.reconfigure(encoding='utf-8')
import os
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'data')+os.sep
def tab(f,col):
    ws=openpyxl.load_workbook(D+f,data_only=True).worksheets[0]; out={}
    for r in ws.iter_rows(values_only=True):
        r=[c for c in r if c is not None]
        for i,c in enumerate(r[:3]):
            if isinstance(c,int) and 2020<=c<=2070 and len(r)>i+col: out[c]=r[i+col]; break
    return out
bJ=tab('gt0502.xlsx',1); tJ=tab('gt0503.xlsx',1)          # 社人研R5推計 日本人 出生中位
p15_64=tab('s1-1.xlsx',3); p65=tab('s1-1.xlsx',4); ptot=tab('s1-1.xlsx',1)
p20_64=tab('s1-2.xlsx',3)
A2025=671.236; TFR0=1.14
cal=(A2025/TFR0)/(bJ[2025]/tJ[2025])
R=lambda y: bJ[y]/tJ[y]*cal           # 出生率0.01あたりではなく 1.0 あたりの出生数(千人)
ACT={2023:727.288,2024:686.061,2025:A2025}   # 人口動態統計 日本人出生数（千人）
def ramp(y,s=2028,e=2035): return 0 if y<s else (1 if y>=e else (y-s+1)/(e-s+1))
SURV=0.99   # 20〜64歳まで生き残る割合（簡略・一律）
SPEND=1.207 # 子1人あたり年間子育て費用 百万円（三澤・竹原2026、0〜18歳計2,172.7万円/18年、預貯金保険除く、2024年価格）
GDP25=663.5 # 2025年 名目GDP 兆円

def base_births(y): return ACT[y] if y in ACT else TFR0*R(y)
# 「出生率1.14のまま」の基準で、中位推計の20〜64歳人口を補正（2023年以降の出生の差）
def adj(y,lo,hi):
    return sum((bJ[b]-base_births(b))*SURV for b in range(max(2023,y-hi),y-lo+1) if 2023<=b<=2070)
def extra_pop(y,dT,lo,hi):
    return sum(dT*ramp(b)*R(b)*SURV for b in range(max(2027,y-hi),y-lo+1) if b<=2070)

SCEN={  # 名称: (低, 中, 高) の出生率の上がり幅（2035年以降、以後ずっと続くと置く）
 '①結婚が過去の率に戻る(2005年)':None,
 '①結婚が過去の率に戻る(1995年)':None,
 '②お金が理由の差が埋まる':(0.036,0.072,0.136),
 '③家族支出GDP比+1.1%':(0.055,0.11,0.275),
}
if __name__=='__main__':
    import json,os
    f=os.path.join(os.path.dirname(__file__),'marriage_dtfr.json')
    if not os.path.exists(f):
        raise SystemExit('marriage_dtfr.json がありません。先に python marriage.py を実行してください。')
    m=json.load(open(f,encoding='utf-8'))
    for k in m: SCEN[k]=tuple(m[k])
    b41=base_births(2041)
    print(f'基準(出生率1.14のまま) 2041年 {b41:.1f}千人  R(2041)={R(2041):.1f}千/1.0')
    for name,v in SCEN.items():
        if v is None: continue
        for lab,dT in zip(('低','中','高'),v):
            e41=dT*R(2041); cum=sum(dT*ramp(y)*R(y) for y in range(2027,2042))
            # 短期の需要：2041年に生きている追加の子ども（0〜14歳）×子育て費用
            kids=sum(dT*ramp(b)*R(b) for b in range(2027,2042))
            dem=kids*1e3*SPEND*1e6/1e12   # 兆円
            print(f'{name} {lab}: TFR {TFR0+dT:.2f} 2041出生 {b41+e41:.0f}千 (+{e41:.0f}千) 累計2027-41 +{cum:.0f}千 | 2041の子育て消費 +{dem:.2f}兆円 (GDP比{dem/GDP25*100:.2f}%・総額ベース)')
            for y in (2050,2060,2070):
                base=p20_64[y]-adj(y,20,64); ex=extra_pop(y,dT,20,64)
                old=p65[y]; tot=ptot[y]-adj(y,0,200); ext=extra_pop(y,dT,0,200)
                g=ex/base; pc=(1+g)/(1+ext/tot)-1
                print(f'    {y}: 20-64歳 基準{base/1e3:.1f}百万 +{ex/1e3:.2f}百万 → 実質GDP {g*100:+.1f}% / 1人あたりGDP {pc*100:+.1f}% / 65歳以上1人を {base/old:.2f}→{(base+ex)/old:.2f}人で支える')
    for y in (2050,2060,2070):
        print(y,'中位推計そのまま 20-64/65+', round(p20_64[y]/p65[y],2), ' 1.14基準', round((p20_64[y]-adj(y,20,64))/p65[y],2))
