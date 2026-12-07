# ①結婚が過去の率に戻ったら：TFR ≈ Σ5×有配偶率×有配偶出生率（社人研 人口統計資料集 表6-24, 表4-12）
import json,sys; sys.stdout.reconfigure(encoding='utf-8')
M={1995:[0.6,12.6,49.6,76.4,84.7,86.1,85.0],2005:[0.8,10.4,38.2,62.7,72.4,77.5,80.5],2015:[0.5,7.6,34.6,59.0,68.2,70.4,71.5],2020:[0.4,6.5,32.3,57.4,67.7,70.5,70.0]}
F={1995:[627.3,326.1,233.8,123.4,30.8,3.3,0.1],2005:[698.0,363.5,225.4,136.7,49.1,6.4,0.2],2015:[819.8,394.2,247.9,175.9,83.0,15.7,0.4],2020:[784.9,360.1,230.4,169.6,81.8,16.8,0.5]}
tfr=lambda m,f: sum(5*a/100*b/1000 for a,b in zip(m,f))
base=tfr(M[2020],F[2020]); print('2020 再現',round(base,3))
out={}
for y in (1995,2005):
    naive=tfr(M[y],F[2020])
    # 選択効果の補正：2020年より増えた分の既婚女性は、その年齢の有配偶出生率の代わりに
    # 「夫婦全体の15〜49歳平均と同程度ではなく」、15〜24歳は25〜29歳の率(230‰)、25〜29歳は30〜34歳の率(170‰)で産むと置く
    f2=F[2020]; adjv=0
    for i,(m0,m1) in enumerate(zip(M[2020],M[y])):
        rate=f2[i] if i>=3 else (f2[2] if i<2 else f2[3])
        adjv+=5*(m0/100*f2[i]+ (m1-m0)/100*rate)/1000
    r_n=naive/base; r_a=adjv/base
    print(y,'素朴',round(naive,3),'×',round(r_n,3),'| 選択補正',round(adjv,3),'×',round(r_a,3),
          '| 今の1.14に当てると',round(1.14*r_a,2),'〜',round(1.14*r_n,2))
    out[f'①結婚が過去の率に戻る({y}年)']=[round(1.14*(r_a-1)*0.5,3),round(1.14*(r_a-1),3),round(1.14*(r_n-1),3)]
print(out)
import os
json.dump(out,open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'marriage_dtfr.json'),'w',encoding='utf-8'),ensure_ascii=False)
