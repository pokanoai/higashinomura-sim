# 東の村→西の村 シナリオ試算（説明用の簡単なモデル。予測ではない）
import sys, json
sys.stdout.reconfigure(encoding='utf-8')

BASE = dict(
    Y0=670.0,        # 名目GDP 2026年度（兆円）
    debt0=1.876,     # 国・地方の債務残高/GDP（内閣府 2026年7月試算 2026年度 187.6%）
    pb0=-0.002,      # 国・地方PB/GDP 2026年度
    reff0=0.009,     # 債務の平均金利（低い金利の古い国債が多い）
    real_r=0.005,    # 市場の実質金利
    pot0=0.005,      # 潜在成長率（作る力の伸び）
    pi_star=0.02,    # 落ち着いた物価上昇率
    mat=8.0,         # 平均残存年数：毎年1/8が新しい金利に置き換わる
    a_pi=0.45,       # 需給ギャップ1%→物価+0.45%
    rev_gap=0.4,     # 需給ギャップ1%→財政収支+0.4%GDP（税収が自然に増える）
    acc=0.05,        # v2追加：加速度原理。前の3年の需給ギャップ平均1%→作る力の伸び+0.05%（民間の設備投資。全シナリオ共通）
    acc_pos_only=False,  # Trueならギャップがプラスのときだけ効く
    rate_dem=0.0,    # v3追加：実質金利の上乗せ1%pt→需要 -rate_dem%GDP（金利→需要の経路）
    credit=0.0,      # v4追加：会社の借り入れ。前の3年の需給ギャップ平均1%→会社が銀行から借りて投資する額 +credit%GDP（需要に入る。世の中のお金も増える）
)

def run(name, base=None, inv=0.0, cut=0.0, fair=0.0, consolid=0.0, prem=0.0, inv_eff=0.15, years=15, cool=False):
    """inv:作る力への投資（%GDP, 国債で）, cut:負担率の引き下げ（減税・保険料下げ %GDP）,
    fair:優遇の見直しで増える税収（%GDP）, consolid:緊縮（歳出削減・増税 %GDP）,
    prem:市場が上乗せする金利, inv_eff:投資1%GDPが5年後に潜在成長率を何%上げるか,
    cool:物価が3.5%を超えたら税で冷ます"""
    b = dict(BASE, **(base or {}))
    Y = b['Y0']; D = b['debt0'] * Y; reff = b['reff0']; gap = 0.0
    pot = b['pot0']; realY = 100.0; cap = 100.0; capB = 100.0; pi = b['pi_star']
    rows = []; inv_hist = []; cooltax = 0.0; gap_hist = []; L = 0.0
    for t in range(1, years + 1):
        inv_hist.append(inv)
        # 作る力：5年かけて効く（人・技術が育つまで）
        lagged = sum(inv_hist[max(0, len(inv_hist) - 5):]) / 5 if len(inv_hist) >= 1 else 0
        pot_t = b['pot0'] + inv_eff * lagged * 100 / 100
        # v2：民間投資の加速度効果（売れる見込みが強いほど会社が設備・人に投資→作る力が伸びる）。1年遅れ・3年平均
        g3 = gap_hist[-3:]
        gbar = (sum(g3) / len(g3)) if g3 else 0.0
        if b['acc_pos_only']: gbar = max(0.0, gbar)
        pot_t += b['acc'] * gbar / 100
        cap *= (1 + pot_t); capB *= (1 + b['pot0'])
        # 需要：投資1.0倍、減税・保険料下げ0.7倍、優遇見直し0.2倍（お金持ちは使う割合が小さい）、緊縮1.0倍
        demand_push = 1.0 * inv + 0.7 * cut - 0.2 * fair - 1.0 * consolid - 0.7 * cooltax
        demand_push -= b['rate_dem'] * prem  # v3：上乗せされた実質金利が需要を冷やす
        priv = b['credit'] * gbar / 100       # v4：会社の借り入れによる投資（GDP比）
        demand_push += 1.0 * priv
        # 需要は「もとの作る力」の道筋＋上乗せ。作る力が育てば、同じ需要でもギャップは縮む
        target = (capB + 0.9 * (cap - capB)) * (1 + demand_push * 1.2) / cap - 1  # 作る力が育つと所得も増え、需要も大部分ついてくる
        gap = 0.5 * gap + 0.5 * target * 100
        realY = cap * (1 + gap / 100)
        gap_hist.append(gap)
        # 物価：ギャップ＋金利上乗せによる円安
        pi = b['pi_star'] + b['a_pi'] * gap / 100 + 0.5 * prem
        # 物価が上がりすぎたら税で冷ます（翌年）
        if cool:
            cooltax = max(0.0, min(0.02, (pi - 0.035) * 1.0)) if pi > 0.035 else max(0.0, cooltax - 0.005)
        # 市場金利と債務の平均金利
        i_mkt = max(0.0, pi + b['real_r'] + prem)
        reff += (i_mkt - reff) / b['mat']
        g_nom = (1 + pot_t + (gap - (rows[-1]['gap'] if rows else 0)) / 100) * (1 + pi) - 1
        Y *= (1 + g_nom)
        pb = b['pb0'] - inv - cut + fair + consolid + cooltax + b['rev_gap'] * gap / 100
        interest = reff * D
        D = D + interest - pb * Y
        L = L + priv * Y
        rows.append(dict(year=2026 + t, gap=gap, pi=pi * 100, i=i_mkt * 100, reff=reff * 100,
                         debt=D / Y * 100, intr=interest / Y * 100, realY=realY, pot=pot_t * 100, pb=pb * 100, loans=L / Y * 100))
    return name, rows

def scen(base=None):
    return [
        run('A', base, consolid=0.005),
        run('B', base, inv=0.02, cut=0.01, fair=0.005, cool=True),
        run('C', base, inv=0.0, cut=0.03, fair=0.005, cool=False, inv_eff=0.0),
        run('D', base, inv=0.02, cut=0.01, fair=0.005, prem=0.015, cool=True),
        run('E', base, inv=0.005, fair=0.005),
        run('B優遇見直しなし', base, inv=0.02, cut=0.01, fair=0.0, cool=True),
    ]
def show(label, base=None):
    print('=====', label)
    for name, rows in scen(base):
        r = rows[-1]
        print(f"  {name:10s} 2041 実質GDP {r['realY']:.1f} 作る力の伸び {r['pot']:.2f}% 物価 {r['pi']:.1f}% 金利 {r['i']:.1f}% 債務/GDP {r['debt']:.0f}% 利払い/GDP {r['intr']:.1f}% gap {r['gap']:.2f}")
    return scen(base)
if __name__ == '__main__':
    show('v3 標準（=v2） acc=0.05')
    show('感応度(i) acc=0（需要→作る力の経路なし）', {'acc':0.0})
    show('感応度(ii) 金利→需要 0.4（実質金利+1pt→需要-0.4%GDP）', {'rate_dem':0.4})
    show('感応度(i)+(ii)', {'acc':0.0,'rate_dem':0.4})
    print('===== 感応度：ルール4の強さ（inv_eff）を変えたB')
    for e in (0.0, 0.05, 0.10, 0.15, 0.25):
        r = run('B', inv=0.02, cut=0.01, fair=0.005, cool=True, inv_eff=e)[1][-1]
        print(f"  inv_eff={e:.2f}  2041 実質GDP {r['realY']:.1f} 債務/GDP {r['debt']:.0f}% 物価 {r['pi']:.1f}%")
    show('感応度(iii) 会社の借り入れ 0.25（ギャップ1%→銀行借入で投資+0.25%GDP）', {'credit':0.25})
    show('感応度(iii) 会社の借り入れ 0.5', {'credit':0.5})
    print('===== 会社の借り入れ0.25のとき、国の投資を減らしたB（物価を元の3.2%に合わせる）')
    for v in (0.02, 0.015, 0.0125):
        r = run('B', base={'credit':0.25}, inv=v, cut=0.01, fair=0.005, cool=True)[1][-1]
        print(f"  inv={v:.4f}  2041 実質GDP {r['realY']:.1f} 債務/GDP {r['debt']:.0f}% 物価 {r['pi']:.1f}% 会社の借入増 GDP比+{r['loans']:.1f}%")
