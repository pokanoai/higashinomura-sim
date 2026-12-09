# 東の村→西の村 シナリオ試算 v5（説明用の簡単なモデル。予測ではない）
# v5（2026-12）：4つの視点のレビューを受けて改良
#   ・国債の利子が民間の所得になり、一部が買い物に回る（日銀が持つ分は国庫に戻るので除く）
#   ・会社の借り入れ（景気が良いと銀行から借りて投資）に、返済と利息を入れた
#   ・作る力への投資を「早く効くもの（設備・技術）」と「遅く効くもの（子育て・教育。15年後から）」に分けた
#   ・赤字で新しく出す国債は、その年の市場の金利で借りる
#   ・円安による物価の上乗せは、3年で消える一度きりの効果にした
#   ・物価を冷ます税は、翌年の収支に入る（時期のずれを直した）
#   ・感応度用：日銀が物価と景気に合わせて利上げする（taylor）、需要の効果が薄れる（fade）
# v4 までの版は sim_west_v4.py
import sys
sys.stdout.reconfigure(encoding='utf-8')

BASE = dict(
    Y0=670.0,        # 名目GDP 2026年度（兆円）
    debt0=1.876,     # 国・地方の債務残高/GDP（内閣府 2026年7月試算 2026年度 187.6%）
    pb0=-0.002,      # 国・地方PB/GDP 2026年度
    reff0=0.009,     # 債務の平均金利（低い金利の古い国債が多い）
    real_r=0.005,    # 市場の実質金利（日銀が金利を「物価＋0.5%」程度に保つと置く）
    pot0=0.005,      # 作る力の伸び（もともと。内閣府の見通し並み）
    pi_star=0.02,    # 落ち着いた物価上昇率
    mat=8.0,         # 国債の平均残存年数：毎年1/8が新しい金利に置き換わる
    a_pi=0.45,       # 需給ギャップ1%→物価+0.45%
    rev_gap=0.4,     # 需給ギャップ1%→財政収支+0.4%GDP（税収が自然に増える）
    acc=0.05,        # 前の3年の需給ギャップ平均1%→作る力の伸び+0.05%（会社の投資が作る力を伸ばす）
    follow=0.9,      # 作る力が育った分のうち、需要が自然についてくる割合
    rate_dem=0.0,    # 実質金利の上乗せ1%pt→需要 -rate_dem%GDP
    # v5：国債の利子→民間の所得
    mpc_int=0.15,    # 利子の増えた分のうち、買い物に回る割合（持つ人はお金持ちに偏るので小さい）
    boj_share=0.5,   # 日銀が持つ割合（その利子は国庫に戻るので所得にならない）
    # v5：会社の借り入れ
    credit=0.25,     # 前の3年の需給ギャップ平均1%→会社が銀行から借りて投資する額 +credit%GDP
    rep=1/7,         # 毎年返す割合（残高の1/7）
    spread_L=0.01,   # 貸出の金利＝市場の金利＋1%
    mpc_rep=0.5,     # 返済で減る買い物の割合
    mpc_bank=0.2,    # 会社が払う利息のうち、預金者などの所得として買い物に戻る割合
    # v5：遅く効く投資（子育て・教育）
    hc_share=0.5,    # 作る力への投資のうち、子育て・教育の割合
    hc_lag=15,       # 子育て・教育が作る力になるまでの年数
    # 感応度用
    taylor=False,    # 日銀が物価（目標超え1%→+0.5%）と景気（ギャップ1%→+0.5%）に合わせて利上げ
    fade=0.0,        # 国が使ったお金の需要の効果が毎年この割合で薄れる
    # v6（2026-12）：議論で受けた指摘を試すための置き方（既定はすべて0＝これまでと同じ結果）
    ai=0.0,          # AIで作る力の伸びが上がる分（例：0.0034＝年+0.34%ポイント）
    ai_base=0.0,     # 東の村（もとの道筋）のAI上乗せ（例：0.0011）
    adapt=0.0,       # 物価の予想が実際の物価につられる割合（例：0.3）
    fair_inv=0.0,    # 金庫への重い税で見直した分のうち、会社が投資に回す割合（例：0.3）
    cool_cap=0.02,   # 冷ます税の上限（%GDP）
    cool_k=1.0,      # 冷ます税の強さ（3.5%超過分の何倍）
)

def run(name, base=None, inv=0.0, cut=0.0, fair=0.0, consolid=0.0, prem=0.0, inv_eff=0.15, years=15, cool=False):
    """inv:作る力への投資（%GDP, 国債で）, cut:負担率の引き下げ（減税・保険料下げ %GDP）,
    fair:優遇の見直しで増える税収（%GDP）, consolid:緊縮（歳出削減・増税 %GDP）,
    prem:市場が上乗せする金利, inv_eff:投資1%GDPが作る力の伸びを年何%上げるか（5年かけて／子育て・教育は hc_lag 年後から）,
    cool:物価が3.5%を超えたら翌年、税で冷ます"""
    b = dict(BASE, **(base or {}))
    Y = b['Y0']; D = b['debt0'] * Y; reff = b['reff0']; gap = 0.0
    realY = 100.0; cap = 100.0; capB = 100.0; pi = b['pi_star']; pe = b['pi_star']
    rows = []; inv_hist = []; gap_hist = []; L = 0.0
    cooltax = 0.0; cool_prev = 0.0
    intr0 = b['debt0'] * b['reff0']; intr_prev = intr0; Lr_prev = 0.0; iL_prev = 0.0
    fast = 1 - b['hc_share']; slow = b['hc_share']
    rr_extra = 0.0
    for t in range(1, years + 1):
        inv_hist.append(inv + b['fair_inv'] * fair)
        # 作る力：設備・技術は5年かけて効く。子育て・教育は hc_lag 年後から5年かけて効く
        lag_fast = sum(inv_hist[-5:]) / 5
        h0 = len(inv_hist) - b['hc_lag']
        lag_slow = sum(inv_hist[max(0, h0 - 5):max(0, h0)]) / 5 if h0 > 0 else 0.0
        pot_t = b['pot0'] + b['ai'] + inv_eff * (fast * lag_fast + slow * lag_slow)
        g3 = gap_hist[-3:]
        gbar = (sum(g3) / len(g3)) if g3 else 0.0
        pot_t += b['acc'] * gbar / 100
        cap *= (1 + pot_t); capB *= (1 + b['pot0'] + b['ai_base'])
        # 需要：投資1.0倍、減税・保険料下げ0.7倍、優遇見直し0.2倍、緊縮1.0倍、冷ます税0.7倍（前年に決めた分）
        policy = 1.0 * inv + 0.7 * cut - 0.2 * fair + 1.0 * b['fair_inv'] * fair - 1.0 * consolid
        policy *= (1 - b['fade']) ** (t - 1)
        demand_push = policy - 0.7 * cool_prev - b['rate_dem'] * (prem + rr_extra)  # 実質金利の上乗せ（市場の上乗せ＋日銀の利上げ分、前年）
        # 国債の利子が民間の所得になる（日銀分を除く）
        demand_push += b['mpc_int'] * (1 - b['boj_share']) * (intr_prev - intr0)
        # 会社の借り入れ：新しく借りる分は投資になり、返済と利息は買い物を減らす
        priv = max(0.0, b['credit'] * gbar / 100)
        repay = b['rep'] * Lr_prev
        intL = iL_prev * Lr_prev
        demand_push += priv - b['mpc_rep'] * repay - (1 - b['mpc_bank']) * intL
        target = (capB + b['follow'] * (cap - capB)) * (1 + demand_push * 1.2) / cap - 1
        gap = 0.5 * gap + 0.5 * target * 100
        realY = cap * (1 + gap / 100)
        gap_hist.append(gap)
        # 物価：ギャップ＋円安の一度きりの上乗せ（3年で消える）
        prem_pi = 0.5 * prem * max(0.0, 1 - (t - 1) / 3)
        pi = pe + b['a_pi'] * gap / 100 + prem_pi
        pe = (1 - b['adapt']) * pe + b['adapt'] * pi
        # 市場の金利
        i_mkt = pi + b['real_r'] + prem
        if b['taylor']:
            i_mkt += 0.5 * (pi - b['pi_star']) + 0.5 * gap / 100
        i_mkt = max(0.0, i_mkt)
        rr_extra = max(0.0, i_mkt - pi - b['real_r'] - prem)
        g_nom = (1 + pot_t + (gap - (rows[-1]['gap'] if rows else 0)) / 100) * (1 + pi) - 1
        Y *= (1 + g_nom)
        pb = b['pb0'] - inv - cut + fair + consolid + cool_prev + b['rev_gap'] * gap / 100
        # 古い国債は毎年1/mat が新しい金利に置き換わる
        reff += (i_mkt - reff) / b['mat']
        interest = reff * D
        D_new = D + interest - pb * Y
        # 赤字で新しく出す国債は、その年の市場の金利で借りる
        if D_new > D:
            reff = (reff * D + i_mkt * (D_new - D)) / D_new
        D = D_new
        # 物価が上がりすぎたら、翌年に税で冷ます
        cool_prev = cooltax
        if cool:
            cooltax = max(0.0, min(b['cool_cap'], b['cool_k'] * (pi - 0.035))) if pi > 0.035 else max(0.0, cooltax - 0.005)
        L = max(0.0, L + (priv - repay) * Y)
        Lr_prev = L / Y; iL_prev = i_mkt + b['spread_L']; intr_prev = interest / Y
        rows.append(dict(year=2026 + t, gap=gap, pi=pi * 100, i=i_mkt * 100, reff=reff * 100,
                         debt=D / Y * 100, intr=interest / Y * 100, realY=realY, pot=pot_t * 100,
                         pb=pb * 100, loans=L / Y * 100))
    return name, rows

SCEN = {
    'A': dict(consolid=0.005),
    'B': dict(inv=0.02, cut=0.01, fair=0.005, cool=True),
    'C': dict(inv=0.0, cut=0.03, fair=0.005, cool=False, inv_eff=0.0),
    'D': dict(inv=0.02, cut=0.01, fair=0.005, prem=0.015, cool=True),
    'E': dict(inv=0.005, fair=0.005),
}

def scen(base=None, years=15):
    return [run(k, base, years=years, **v) for k, v in SCEN.items()] + \
           [run('B優遇見直しなし', base, years=years, inv=0.02, cut=0.01, fair=0.0, cool=True)]

def show(label, base=None):
    print('=====', label)
    for name, rows in scen(base):
        r = rows[-1]
        print(f"  {name:10s} 2041 実質GDP {r['realY']:.1f} 作る力の伸び {r['pot']:.2f}% 物価 {r['pi']:.1f}% 金利 {r['i']:.1f}% 債務/GDP {r['debt']:.0f}% 利払い/GDP {r['intr']:.1f}% gap {r['gap']:.2f} 会社の借入 {r['loans']:.1f}%")

if __name__ == '__main__':
    show('v5 標準')
    show('感応度：日銀が物価と景気に合わせて利上げ（taylor）', {'taylor': True})
    show('感応度：需要の効果が毎年15%薄れる（fade）', {'fade': 0.15})
    show('感応度：物価を2%に固定（a_pi=0）', {'a_pi': 0.0})
    show('感応度：日銀分を短い金利で（mat=4）', {'mat': 4.0})
    show('感応度：市場の金利を物価＋1.5%（real_r=0.015）', {'real_r': 0.015})
    show('感応度：会社の借り入れなし（credit=0）', {'credit': 0.0})
    show('感応度：子育て・教育も5年で効く（hc_share=0）', {'hc_share': 0.0})
    show('v4 に近い置き方（利子の所得・借り入れなし、hc_share=0）', {'mpc_int': 0.0, 'credit': 0.0, 'hc_share': 0.0})
    print('===== 感応度：作る力への投資の効き目（inv_eff）を変えたB')
    for e in (0.0, 0.05, 0.10, 0.15, 0.25):
        r = run('B', inv_eff=e, **{k: v for k, v in SCEN['B'].items()})[1][-1]
        print(f"  inv_eff={e:.2f}  2041 実質GDP {r['realY']:.1f} 債務/GDP {r['debt']:.0f}% 物価 {r['pi']:.1f}%")
    print('===== 40年に延ばす')
    for name, rows in scen(years=40)[:2]:
        print(' ', name, ' '.join(f"{r['year']}:{r['debt']:.0f}%/物価{r['pi']:.1f}" for r in rows if r['year'] in (2031, 2041, 2051, 2066)))
