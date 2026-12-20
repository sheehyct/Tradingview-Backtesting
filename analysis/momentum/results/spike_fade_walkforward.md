# TVB-51 walk-forward on the spike alerts

```
SCORED WINDOW 2026-07-16 to 2026-12-17: 26,323 alerts on 155 days, 173 coins; $500 a trade; cost 0.032% a trade

ALL COINS
  method    traded     of   avg % after cost in profit   total $ after cost days up/down worst day $ short avg % buy avg %   after-cost total against ALWAYS (90% range)
  ALWAYS    26,323 26,323  +0.060     +0.028       62%    +7,957     +3,745       103/52      -2,452      -0.017    +0.125
  FOLLOW    16,479 26,323  +0.058     +0.026       61%    +4,771     +2,134        88/35      -2,538      -0.034    +0.109   -1,611  (-6,212 to +3,531)
  ONLINE    20,571 26,323  +0.066     +0.034       62%    +6,802     +3,511       110/45      -2,452      -0.001    +0.115   -234  (-3,027 to +2,599)
  RETRAIN   19,300 26,323  +0.103     +0.071       63%    +9,923     +6,835       107/48      -2,339      +0.031    +0.165   +3,090  (-1,203 to +7,895)
  RECENT    17,995 26,323  +0.118     +0.086       63%   +10,582     +7,702       109/46      -1,619      +0.039    +0.175   +3,957  (-254 to +8,859)
  HOLD      19,957 26,323  +0.025     -0.007       60%    +2,544       -649       105/47      -2,538      -0.055    +0.062   -4,394  (-9,138 to +214)

  after-cost total on $500 a trade, by month (trades)
  method             2026-07           2026-08           2026-09           2026-10           2026-11           2026-12
  ALWAYS      +1,255 (2,697)      -241 (5,587)    +1,077 (4,691)    -2,150 (5,445)    +1,522 (5,377)    +2,281 (2,526)
  FOLLOW      +1,255 (2,697)    -2,361 (3,648)    +1,001 (2,789)    -1,220 (1,794)      +898 (3,642)    +2,562 (1,909)
  ONLINE      +1,147 (2,347)    -1,236 (4,543)      +447 (3,865)      -892 (3,941)    +1,710 (3,835)    +2,334 (2,040)
  RETRAIN       +896 (2,074)      -302 (4,481)    +1,087 (3,792)      +243 (4,182)    +3,377 (2,858)    +1,535 (1,913)
  RECENT        +991 (2,113)      +412 (4,316)    +1,474 (3,432)      +192 (3,297)    +3,171 (3,209)    +1,462 (1,628)
  HOLD        +1,607 (2,697)    -2,796 (5,012)      -229 (3,720)    -1,711 (3,108)      -107 (4,098)    +2,587 (1,322)

MFP-LISTED COINS ONLY (same methods, taught on every coin)
  method    traded     of   avg % after cost in profit   total $ after cost days up/down worst day $ short avg % buy avg %   after-cost total against ALWAYS (90% range)
  ALWAYS     4,478  4,478  +0.046     +0.014       60%    +1,040       +323        99/56        -360      -0.026    +0.101
  FOLLOW     2,764  4,478  +0.029     -0.003       59%      +407        -35        81/40        -360      -0.127    +0.103   -358  (-1,162 to +485)
  ONLINE     3,123  4,478  +0.044     +0.012       59%      +693       +193        93/61        -232      -0.023    +0.086   -130  (-808 to +574)
  RETRAIN    2,970  4,478  +0.098     +0.066       61%    +1,457       +982       100/54        -206      +0.039    +0.141   +659  (-221 to +1,699)
  RECENT     2,710  4,478  +0.103     +0.071       60%    +1,389       +956       100/52        -140      +0.026    +0.145   +633  (-346 to +1,768)
  HOLD       3,363  4,478  -0.013     -0.045       57%      -216       -754        91/58        -475      -0.176    +0.051   -1,077  (-1,997 to -182)

  after-cost total on $500 a trade, by month (trades)
  method             2026-07           2026-08           2026-09           2026-10           2026-11           2026-12
  ALWAYS         +34 (  408)       +30 (  856)       -50 (  778)      -336 (  973)      -228 (  999)      +873 (  464)
  FOLLOW         +34 (  408)      -339 (  552)      +169 (  479)      -300 (  319)      -285 (  660)      +686 (  346)
  ONLINE         +27 (  291)      -262 (  608)       -99 (  627)      -238 (  601)       -64 (  640)      +830 (  356)
  RETRAIN         +6 (  299)       +90 (  657)       -81 (  614)       -33 (  640)      +238 (  453)      +762 (  307)
  RECENT          +3 (  313)      +187 (  587)       +36 (  532)       -98 (  512)      +148 (  518)      +680 (  248)
  HOLD          +114 (  408)      -530 (  745)      -227 (  630)      -340 (  579)      -343 (  752)      +572 (  249)

DO THE FORECASTS SORT THE ALERTS? actual 10-minute result by fifth of forecast, lowest first
  ONLINE  +0.051% (forecast -0.186%)  +0.029% (forecast +0.100%)  +0.054% (forecast +0.248%)  +0.017% (forecast +0.410%)  +0.151% (forecast +0.910%)
  RETRAIN -0.039% (forecast -0.201%)  -0.010% (forecast +0.050%)  +0.041% (forecast +0.156%)  +0.082% (forecast +0.270%)  +0.229% (forecast +0.637%)
  RECENT  -0.091% (forecast -0.313%)  +0.003% (forecast +0.018%)  +0.046% (forecast +0.150%)  +0.107% (forecast +0.296%)  +0.237% (forecast +0.707%)

HOW EACH ADAPTED
  share of each side's alerts traded, by month (shorts / buys)
  method         2026-07       2026-08       2026-09       2026-10       2026-11       2026-12
  FOLLOW     100% / 100%    62% /  69%    39% /  80%     4% /  50%    53% /  76%    49% / 100%
  ONLINE      87% /  87%    78% /  85%    73% /  91%    68% /  75%    58% /  79%    73% /  88%
  RETRAIN     82% /  72%    81% /  80%    82% /  80%    72% /  80%    61% /  49%    69% /  82%
  RECENT      83% /  74%    78% /  77%    63% /  83%    47% /  68%    52% /  64%    53% /  75%
  HOLD       100% / 100%    92% /  86%    59% / 100%     0% /  90%    36% / 100%     0% / 100%
  HOLD: the exit it used, by month (alerts at each hold in minutes; share stood aside)
    2026-07 short  15m x1,355; stood aside 0%
    2026-07 buy    15m x1,342; stood aside 0%
    2026-08 short  10m x1,240, 15m x1,792; stood aside 8%
    2026-08 buy    10m x318, 15m x2,237; stood aside 14%
    2026-09 short  10m x2,363; stood aside 41%
    2026-09 buy    10m x904, 15m x1,424; stood aside 0%
    2026-10 short  1m x600, 2m x132, 3m x40, 10m x1,233; stood aside 100%
    2026-10 buy    1m x1,828, 3m x181, 15m x1,431; stood aside 10%
    2026-11 short  1m x472, 10m x495, 15m x1,027; stood aside 64%
    2026-11 buy    1m x2,423, 10m x960; stood aside 0%
    2026-12 short  1m x163, 10m x591, 15m x450; stood aside 100%
    2026-12 buy    10m x1,322; stood aside 0%
  ONLINE: its five largest weights at each month end (+ = it expects a better fade)
    2026-06  US-open hour -0.245; line distance % +0.157; normal 15m range % +0.156; minutes into the bar -0.149; liquidity rank -0.076
    2026-07  line distance % +0.132; normal 15m range % +0.131; alerts last hour, other way -0.094; hour (cos) -0.062; minutes into the bar -0.059
    2026-08  hour (cos) -0.131; weekend -0.108; minutes into the bar -0.106; hour (sin) -0.096; alerts last hour, other way -0.096
    2026-09  US-open hour -0.137; alerts last hour, same way +0.120; line distance % +0.105; normal 15m range % +0.105; alerts last hour, other way +0.102
    2026-10  minutes into the bar -0.229; same coin alerted last bar +0.223; alerts last hour, same way +0.146; line distance % +0.116; normal 15m range % +0.115
    2026-11  line distance % +0.156; hour (sin) +0.155; normal 15m range % +0.154; US-open hour -0.152; alerts last hour, same way +0.145
    2026-12  same coin alerted last bar +0.259; coins already alerting this bar -0.192; alerts last hour, same way +0.165; line distance % +0.119; normal 15m range % +0.117
  RETRAIN: the five inputs it leaned on most, first and last rebuild
    2026-07-16  line distance % 10%; alerts last hour, same way 10%; coins already alerting this bar 10%; normal 15m range % 10%; alerts last hour, other way 9%
    2026-12-17  alerts last hour, same way 17%; alerts last hour, other way 13%; coins already alerting this bar 11%; hour (sin) 10%; line distance % 9%
  RECENT: the five inputs it leaned on most, first and last rebuild
    2026-07-16  line distance % 10%; alerts last hour, same way 10%; coins already alerting this bar 10%; normal 15m range % 10%; alerts last hour, other way 9%
    2026-12-17  line distance % 26%; alerts last hour, same way 18%; minutes into the bar 13%; hour (cos) 8%; hour (sin) 6%
```
