### Baselines (control, PROPOSAL arms off)

| package | policy | layout | 1v1 mid k2 / mean | 1v1 late k2 / mean | 2v2 mid k2 / mean | 2v2 late k2 / mean |
|---|---|---|---|---|---|---|
| current | greedy | copy | 62 / 3.596 | 32 / 4.169 | 196 / 2.118 | 162 / 2.434 |
| current | greedy | cross | 62 / 3.596 | 32 / 4.169 | 174 / 2.390 | 132 / 2.794 |
| current | bank | copy | 56 / 3.721 | 28 / 4.353 | 188 / 2.228 | 158 / 2.522 |
| current | bank | cross | 56 / 3.721 | 28 / 4.353 | 162 / 2.493 | 120 / 2.934 |
| decided | greedy | copy | 68 / 3.574 | 38 / 4.154 | 198 / 2.110 | 162 / 2.419 |
| decided | greedy | cross | 68 / 3.574 | 38 / 4.154 | 182 / 2.346 | 136 / 2.735 |
| decided | bank | copy | 64 / 3.588 | 34 / 4.250 | 198 / 2.191 | 162 / 2.463 |
| decided | bank | cross | 64 / 3.588 | 34 / 4.250 | 178 / 2.404 | 138 / 2.809 |
| drain | greedy | copy | 62 / 4.191 | 32 / 4.794 | 170 / 2.559 | 144 / 2.868 |
| drain | bank | copy | 56 / 4.353 | 28 / 5.059 | 158 / 2.713 | 136 / 3.015 |
| drain_counter | greedy | copy | 68 / 4.154 | 38 / 4.772 | 174 / 2.522 | 144 / 2.853 |
| drain_counter | bank | copy | 64 / 4.235 | 34 / 4.934 | 172 / 2.640 | 142 / 2.963 |

N ceiling (turn-2 KOs of 272): 1v1 mid 90, 1v1 late 52, 2v2 mid 232, 2v2 late 202.

### D-16 partner borrow

| arm | package | gate failures (policy/layout: cells) | worst mean change | inert | effect count (all grids) |
|---|---|---|---|---|---|
| b16_a | current | greedy/copy: 2v2 mid, 2v2 late; greedy/cross: 2v2 mid, 2v2 late; bank/copy: 2v2 mid, 2v2 late; bank/cross: 2v2 mid, 2v2 late | -0.118 | no | 3320 |
| b16_a | decided | greedy/copy: 2v2 mid, 2v2 late; greedy/cross: 2v2 mid, 2v2 late; bank/copy: 2v2 mid, 2v2 late; bank/cross: 2v2 mid, 2v2 late | -0.140 | no | 4322 |
| b16_a | drain | greedy/copy: 2v2 mid, 2v2 late; bank/copy: 2v2 mid, 2v2 late | -0.074 | no | 992 |
| b16_a | drain_counter | greedy/copy: 2v2 mid, 2v2 late; bank/copy: 2v2 mid, 2v2 late | -0.213 | no | 1512 |
| b16_a_repay | current | greedy/copy: 2v2 late; greedy/cross: 2v2 mid, 2v2 late; bank/copy: 2v2 mid, 2v2 late | +0.000 | no | 3210 |
| b16_a_repay | decided | greedy/copy: 2v2 mid, 2v2 late; greedy/cross: 2v2 mid, 2v2 late | -0.059 | no | 3826 |
| b16_a_repay | drain | greedy/copy: 2v2 late; bank/copy: 2v2 mid, 2v2 late | +0.000 | no | 1118 |
| b16_a_repay | drain_counter | greedy/copy: 2v2 mid, 2v2 late; bank/copy: 2v2 mid | -0.085 | no | 1508 |
| b16_b | current | greedy/copy: 2v2 mid, 2v2 late; greedy/cross: 2v2 late; bank/copy: 2v2 mid, 2v2 late; bank/cross: 2v2 mid, 2v2 late | -0.044 | no | 636 |
| b16_b | decided | greedy/copy: 2v2 mid, 2v2 late; greedy/cross: 2v2 late; bank/copy: 2v2 mid, 2v2 late; bank/cross: 2v2 mid, 2v2 late | -0.051 | no | 568 |
| b16_b | drain | greedy/copy: 2v2 mid, 2v2 late; bank/copy: 2v2 mid, 2v2 late | -0.125 | no | 1038 |
| b16_b | drain_counter | greedy/copy: 2v2 mid, 2v2 late; bank/copy: 2v2 mid, 2v2 late | -0.132 | no | 878 |
| b16_c | current | greedy/copy: 2v2 mid, 2v2 late; greedy/cross: 2v2 mid, 2v2 late; bank/copy: 2v2 mid, 2v2 late; bank/cross: 2v2 mid, 2v2 late | -0.110 | no | 2440 |
| b16_c | decided | greedy/copy: 2v2 mid, 2v2 late; greedy/cross: 2v2 mid, 2v2 late; bank/copy: 2v2 mid, 2v2 late; bank/cross: 2v2 mid, 2v2 late | -0.147 | no | 3148 |
| b16_c | drain | greedy/copy: 2v2 mid, 2v2 late; bank/copy: 2v2 mid, 2v2 late | -0.074 | no | 692 |
| b16_c | drain_counter | greedy/copy: 2v2 mid, 2v2 late; bank/copy: 2v2 mid, 2v2 late | -0.107 | no | 1044 |
| b16_r | current | none | +0.000 | yes | 46 |
| b16_r | decided | none | -0.015 | no | 192 |
| b16_r | drain | none | -0.007 | no | 18 |
| b16_r | drain_counter | none | +0.000 | yes | 18 |
| b16_rcast | current | greedy/copy: 2v2 mid, 2v2 late; greedy/cross: 2v2 late; bank/copy: 2v2 mid; bank/cross: 2v2 mid, 2v2 late | -0.037 | no | 632 |
| b16_rcast | decided | greedy/copy: 2v2 mid, 2v2 late; greedy/cross: 2v2 mid, 2v2 late; bank/copy: 2v2 mid, 2v2 late; bank/cross: 2v2 mid, 2v2 late | -0.066 | no | 754 |
| b16_rcast | drain | greedy/copy: 2v2 mid, 2v2 late; bank/copy: 2v2 mid, 2v2 late | -0.132 | no | 954 |
| b16_rcast | drain_counter | greedy/copy: 2v2 mid, 2v2 late; bank/copy: 2v2 mid, 2v2 late | -0.140 | no | 820 |
| b16_b_repay | current | greedy/cross: 2v2 late; bank/cross: 2v2 mid, 2v2 late | -0.037 | no | 676 |
| b16_b_repay | decided | greedy/cross: 2v2 late; bank/cross: 2v2 mid, 2v2 late | -0.037 | no | 704 |
| b16_b_repay | drain | none | +0.000 | no | 1006 |
| b16_b_repay | drain_counter | none | +0.000 | no | 1388 |
| b16_c_repay | current | greedy/copy: 2v2 late; greedy/cross: 2v2 mid; bank/copy: 2v2 mid, 2v2 late | -0.051 | no | 2313 |
| b16_c_repay | decided | greedy/copy: 2v2 mid, 2v2 late; greedy/cross: 2v2 mid, 2v2 late; bank/copy: 2v2 late | -0.088 | no | 2813 |
| b16_c_repay | drain | greedy/copy: 2v2 late; bank/copy: 2v2 mid, 2v2 late | -0.059 | no | 705 |
| b16_c_repay | drain_counter | greedy/copy: 2v2 mid, 2v2 late; bank/copy: 2v2 mid, 2v2 late | -0.092 | no | 1034 |
| b16_rcast_repay | current | bank/cross: 2v2 mid, 2v2 late | -0.022 | no | 504 |
| b16_rcast_repay | decided | greedy/copy: 2v2 late; bank/copy: 2v2 mid, 2v2 late; bank/cross: 2v2 mid, 2v2 late | -0.044 | no | 556 |
| b16_rcast_repay | drain | none | +0.000 | no | 666 |
| b16_rcast_repay | drain_counter | greedy/copy: 2v2 mid, 2v2 late; bank/copy: 2v2 mid, 2v2 late | -0.118 | no | 388 |
| b16_b_repay2 | current | greedy/cross: 2v2 late; bank/cross: 2v2 mid, 2v2 late | -0.037 | no | 672 |
| b16_b_repay2 | decided | bank/cross: 2v2 mid | -0.029 | no | 540 |
| b16_b_repay2 | drain | none | +0.000 | no | 1050 |
| b16_b_repay2 | drain_counter | none | +0.000 | no | 678 |
| b16_rcast_repay2 | current | bank/cross: 2v2 mid, 2v2 late | -0.022 | no | 612 |
| b16_rcast_repay2 | decided | bank/copy: 2v2 late; bank/cross: 2v2 mid | -0.037 | no | 524 |
| b16_rcast_repay2 | drain | none | +0.000 | no | 954 |
| b16_rcast_repay2 | drain_counter | greedy/copy: 2v2 mid; bank/copy: 2v2 mid, 2v2 late | -0.088 | no | 404 |
| b16_b_once | current | bank/cross: 2v2 mid, 2v2 late | -0.022 | no | 352 |
| b16_b_once | decided | greedy/cross: 2v2 late; bank/copy: 2v2 mid, 2v2 late; bank/cross: 2v2 mid | -0.029 | no | 324 |
| b16_b_once | drain | greedy/copy: 2v2 mid; bank/copy: 2v2 mid | -0.051 | no | 300 |
| b16_b_once | drain_counter | greedy/copy: 2v2 mid; bank/copy: 2v2 mid, 2v2 late | -0.088 | no | 272 |
| b16_rcast_once | current | bank/cross: 2v2 mid | -0.007 | no | 340 |
| b16_rcast_once | decided | bank/copy: 2v2 mid, 2v2 late; bank/cross: 2v2 mid, 2v2 late | -0.029 | no | 482 |
| b16_rcast_once | drain | greedy/copy: 2v2 mid; bank/copy: 2v2 mid | -0.074 | no | 318 |
| b16_rcast_once | drain_counter | greedy/copy: 2v2 mid; bank/copy: 2v2 mid, 2v2 late | -0.103 | no | 278 |
| b16_b_once_repay | current | bank/cross: 2v2 mid, 2v2 late | -0.022 | no | 360 |
| b16_b_once_repay | decided | greedy/cross: 2v2 late; bank/cross: 2v2 mid | -0.022 | no | 322 |
| b16_b_once_repay | drain | none | +0.000 | no | 300 |
| b16_b_once_repay | drain_counter | bank/copy: 2v2 mid | -0.029 | no | 272 |

### D-20 Hammer Sync partner rider

| arm | package | gate failures (policy/layout: cells) | worst mean change | inert | effect count (all grids) |
|---|---|---|---|---|---|
| d20_stack | current | none | -0.007 | no | 420 |
| d20_stack | decided | none | -0.015 | no | 332 |
| d20_stack | drain | none | -0.015 | no | 264 |
| d20_stack | drain_counter | none | -0.007 | no | 208 |
| d20_reselect | current | none | -0.007 | no | 420 |
| d20_reselect | decided | none | -0.015 | no | 332 |
| d20_reselect | drain | none | -0.015 | no | 264 |
| d20_reselect | drain_counter | none | -0.007 | no | 208 |
| d20_cover | current | none | -0.007 | no | 288 |
| d20_cover | decided | none | -0.015 | no | 216 |
| d20_cover | drain | none | -0.015 | no | 164 |
| d20_cover | drain_counter | none | -0.007 | no | 124 |
| d20_stack_pen | current | none | +0.000 | no | 400 |
| d20_stack_pen | decided | none | -0.015 | no | 330 |
| d20_stack_pen | drain | none | +0.000 | yes | 258 |
| d20_stack_pen | drain_counter | none | +0.000 | yes | 204 |
| d20_reselect_pen | current | none | +0.000 | no | 400 |
| d20_reselect_pen | decided | none | -0.015 | no | 330 |
| d20_reselect_pen | drain | none | +0.000 | yes | 258 |
| d20_reselect_pen | drain_counter | none | +0.000 | yes | 204 |
| d20_cover_pen | current | none | +0.000 | no | 268 |
| d20_cover_pen | decided | none | -0.015 | no | 214 |
| d20_cover_pen | drain | none | +0.000 | yes | 158 |
| d20_cover_pen | drain_counter | none | +0.000 | yes | 120 |
| d20_ap4 | current | none | +0.000 | no | 344 |
| d20_ap4 | decided | none | +0.000 | no | 326 |
| d20_ap4 | drain | none | +0.000 | no | 194 |
| d20_ap4 | drain_counter | none | +0.000 | no | 164 |

### D-25 Heavy Overcharge

| arm | package | gate failures (policy/layout: cells) | worst mean change | inert | effect count (all grids) |
|---|---|---|---|---|---|
| oc_all_a | current | bank/copy: 1v1 late; bank/cross: 1v1 late | -0.037 | no | 2110 |
| oc_all_a | decided | bank/copy: 1v1 late; bank/cross: 1v1 late | -0.022 | no | 1794 |
| oc_all_a | drain | bank/copy: 1v1 late | -0.037 | no | 1300 |
| oc_all_a | drain_counter | bank/copy: 1v1 late | -0.022 | no | 1072 |
| oc_all_b | current | bank/copy: 1v1 late; bank/cross: 1v1 late | -0.037 | no | 2106 |
| oc_all_b | decided | bank/copy: 1v1 late; bank/cross: 1v1 late | -0.022 | no | 1788 |
| oc_all_b | drain | bank/copy: 1v1 late | -0.037 | no | 1298 |
| oc_all_b | drain_counter | bank/copy: 1v1 late | -0.022 | no | 1068 |
| oc_dur | current | none | +0.000 | yes | 2072 |
| oc_dur | decided | none | +0.000 | yes | 1722 |
| oc_dur | drain | none | +0.000 | yes | 1282 |
| oc_dur | drain_counter | none | +0.000 | yes | 1038 |
| oc_dur4 | current | none | +0.000 | yes | 620 |
| oc_dur4 | decided | none | +0.000 | yes | 588 |
| oc_dur4 | drain | none | +0.000 | yes | 338 |
| oc_dur4 | drain_counter | none | +0.000 | yes | 300 |
| oc_sj | current | none | +0.000 | yes | 2072 |
| oc_sj | decided | none | +0.000 | yes | 1722 |
| oc_sj | drain | none | +0.000 | yes | 1282 |
| oc_sj | drain_counter | none | +0.000 | yes | 1038 |
| oc_dur_pen | current | none | +0.000 | no | 1896 |
| oc_dur_pen | decided | none | -0.015 | no | 1642 |
| oc_dur_pen | drain | none | +0.000 | no | 1194 |
| oc_dur_pen | drain_counter | none | -0.007 | no | 964 |
| oc_sj_pen | current | none | +0.000 | no | 1896 |
| oc_sj_pen | decided | none | -0.015 | no | 1642 |
| oc_sj_pen | drain | none | +0.000 | no | 1194 |
| oc_sj_pen | drain_counter | none | -0.007 | no | 964 |
| oc_burn_dur | current | none | -0.015 | no | 2056 |
| oc_burn_dur | decided | none | +0.000 | yes | 1718 |
| oc_burn_dur | drain | none | -0.015 | no | 1276 |
| oc_burn_dur | drain_counter | none | +0.000 | yes | 1036 |

### D-32 Fragile Shell (lengthening side)

| arm | package | gate failures (policy/layout: cells) | worst mean change | inert | effect count (all grids) |
|---|---|---|---|---|---|
| shell_12c | current | none | +0.000 | no | 2938 |
| shell_12c | decided | none | +0.000 | no | 3386 |
| shell_12c | drain | none | +0.000 | no | 2722 |
| shell_12c | drain_counter | none | +0.000 | no | 3148 |
| shell_12m | current | none | +0.000 | no | 2938 |
| shell_12m | decided | none | +0.000 | no | 3386 |
| shell_12m | drain | none | +0.000 | no | 2722 |
| shell_12m | drain_counter | none | +0.000 | no | 3148 |
| shell_8c | current | none | +0.000 | no | 2702 |
| shell_8c | decided | none | +0.000 | no | 3108 |
| shell_8c | drain | none | +0.000 | no | 2514 |
| shell_8c | drain_counter | none | +0.000 | no | 2894 |
| shell_6c | current | none | +0.000 | no | 2630 |
| shell_6c | decided | none | +0.000 | no | 3042 |
| shell_6c | drain | none | +0.000 | no | 2446 |
| shell_6c | drain_counter | none | +0.000 | no | 2836 |
| shell_12mit | current | none | +0.000 | no | 0 |
| shell_12mit | decided | none | +0.000 | no | 0 |
| shell_12mit | drain | none | +0.000 | no | 0 |
| shell_12mit | drain_counter | none | +0.000 | no | 0 |
| shell_4c | current | none | +0.000 | no | 2492 |
| shell_4c | decided | none | +0.000 | no | 2922 |
| shell_4c | drain | none | +0.000 | no | 2312 |
| shell_4c | drain_counter | none | +0.000 | no | 2716 |

### D-16 borrows by package (all policy/layout grids of that package summed)

| arm | current | decided | drain lens | drain + counter | lender downgrades (all) | borrower fizzles after borrow (all) |
|---|---|---|---|---|---|---|
| b16_a | 3320 | 4322 | 992 | 1512 | 5680 | 858 |
| b16_a_repay | 3210 | 3826 | 1118 | 1508 | 5468 | 892 |
| b16_b | 636 | 568 | 1038 | 878 | 0 | 0 |
| b16_c | 2440 | 3148 | 692 | 1044 | 5622 | 0 |
| b16_r | 46 | 192 | 18 | 18 | 222 | 4 |
| b16_rcast | 632 | 754 | 954 | 820 | 234 | 0 |
| b16_b_repay | 676 | 704 | 1006 | 1388 | 0 | 0 |
| b16_c_repay | 2313 | 2813 | 705 | 1034 | 5378 | 0 |
| b16_rcast_repay | 504 | 556 | 666 | 388 | 220 | 0 |
| b16_b_repay2 | 672 | 540 | 1050 | 678 | 0 | 0 |
| b16_rcast_repay2 | 612 | 524 | 954 | 404 | 218 | 0 |
| b16_b_once | 352 | 324 | 300 | 272 | 0 | 0 |
| b16_rcast_once | 340 | 482 | 318 | 278 | 216 | 0 |
| b16_b_once_repay | 360 | 322 | 300 | 272 | 0 | 0 |

### AP-drain lens (drain package, copy layout, gated cells): drain holders' win rate and AP drained

| arm | holders' win rate greedy | change | holders' win rate bank | change | AP drained greedy | AP drained bank |
|---|---|---|---|---|---|---|
| off | 0.222 | +0.0 pp | 0.231 | +0.0 pp | 2400 | 2696 |
| b16_a | 0.219 | -0.3 pp | 0.225 | -0.6 pp | 2406 | 2626 |
| b16_a_repay | 0.219 | -0.3 pp | 0.225 | -0.6 pp | 2444 | 2716 |
| b16_b | 0.222 | +0.0 pp | 0.231 | +0.0 pp | 2330 | 2626 |
| b16_c | 0.219 | -0.3 pp | 0.225 | -0.6 pp | 2398 | 2618 |
| b16_r | 0.222 | +0.0 pp | 0.222 | -0.9 pp | 2400 | 2696 |
| b16_rcast | 0.222 | +0.0 pp | 0.222 | -0.9 pp | 2298 | 2614 |
| b16_b_repay | 0.216 | -0.6 pp | 0.225 | -0.6 pp | 2700 | 2972 |
| b16_c_repay | 0.219 | -0.3 pp | 0.225 | -0.6 pp | 2394 | 2586 |
| b16_rcast_repay | 0.222 | +0.0 pp | 0.222 | -0.9 pp | 2503 | 2803 |
| b16_b_repay2 | 0.209 | -1.2 pp | 0.219 | -1.3 pp | 3002 | 3182 |
| b16_rcast_repay2 | 0.212 | -0.9 pp | 0.212 | -1.9 pp | 2926 | 3108 |
| b16_b_once | 0.222 | +0.0 pp | 0.231 | +0.0 pp | 2418 | 2706 |
| b16_rcast_once | 0.222 | +0.0 pp | 0.222 | -0.9 pp | 2418 | 2698 |
| b16_b_once_repay | 0.222 | +0.0 pp | 0.231 | +0.0 pp | 2562 | 2844 |
| d20_stack | 0.222 | +0.0 pp | 0.225 | -0.6 pp | 2392 | 2688 |
| d20_reselect | 0.222 | +0.0 pp | 0.225 | -0.6 pp | 2392 | 2688 |
| d20_cover | 0.222 | +0.0 pp | 0.225 | -0.6 pp | 2392 | 2688 |
| d20_stack_pen | 0.222 | +0.0 pp | 0.225 | -0.6 pp | 2400 | 2696 |
| d20_reselect_pen | 0.222 | +0.0 pp | 0.225 | -0.6 pp | 2400 | 2696 |
| d20_cover_pen | 0.222 | +0.0 pp | 0.225 | -0.6 pp | 2400 | 2696 |
| d20_ap4 | 0.222 | +0.0 pp | 0.241 | +0.9 pp | 2456 | 2720 |
| oc_all_a | 0.222 | +0.0 pp | 0.231 | +0.0 pp | 2400 | 2698 |
| oc_all_b | 0.222 | +0.0 pp | 0.231 | +0.0 pp | 2400 | 2698 |
| oc_dur | 0.222 | +0.0 pp | 0.231 | +0.0 pp | 2400 | 2696 |
| oc_dur4 | 0.222 | +0.0 pp | 0.231 | +0.0 pp | 2400 | 2696 |
| oc_sj | 0.222 | +0.0 pp | 0.231 | +0.0 pp | 2400 | 2696 |
| oc_dur_pen | 0.222 | +0.0 pp | 0.234 | +0.3 pp | 2396 | 2658 |
| oc_sj_pen | 0.222 | +0.0 pp | 0.234 | +0.3 pp | 2396 | 2658 |
| oc_burn_dur | 0.222 | +0.0 pp | 0.231 | +0.0 pp | 2400 | 2696 |
| shell_12c | 0.222 | +0.0 pp | 0.234 | +0.3 pp | 2518 | 2824 |
| shell_12m | 0.222 | +0.0 pp | 0.234 | +0.3 pp | 2518 | 2824 |
| shell_8c | 0.222 | +0.0 pp | 0.231 | +0.0 pp | 2484 | 2778 |
| shell_6c | 0.222 | +0.0 pp | 0.228 | -0.3 pp | 2472 | 2760 |
| shell_12mit | 0.222 | +0.0 pp | 0.231 | +0.0 pp | 2496 | 2790 |
| shell_4c | 0.222 | +0.0 pp | 0.231 | +0.0 pp | 2432 | 2726 |

Drain holders in the drain lens: balloom, cinislug, deghoul, keyper, kitsauto.

### Win rate by type (current package, copy layout, gated cells pooled)

| arm | greedy: largest type shift | type | bank: largest type shift | type | bank: second | type |
|---|---|---|---|---|---|---|
| b16_a | -1.6 pp | Glitched | -4.7 pp | Forked | +1.6 pp | Block |
| b16_a_repay | +0.0 pp | Block | -6.2 pp | Forked | +1.6 pp | Burned |
| b16_b | +0.0 pp | Block | +0.0 pp | Block | +0.0 pp | Bot |
| b16_c | -1.6 pp | Glitched | -4.7 pp | Forked | +1.6 pp | Block |
| b16_r | +0.0 pp | Block | +0.0 pp | Block | +0.0 pp | Bot |
| b16_rcast | +0.0 pp | Block | +0.0 pp | Block | +0.0 pp | Bot |
| b16_b_repay | -3.1 pp | Encrypted | -3.1 pp | Encrypted | +0.0 pp | Block |
| b16_c_repay | +0.0 pp | Block | -6.2 pp | Forked | +1.6 pp | Block |
| b16_rcast_repay | +0.0 pp | Block | +0.0 pp | Block | +0.0 pp | Bot |
| b16_b_repay2 | -3.1 pp | Encrypted | -3.1 pp | Encrypted | +0.0 pp | Block |
| b16_rcast_repay2 | -3.1 pp | Encrypted | -3.1 pp | Encrypted | +0.0 pp | Block |
| b16_b_once | +0.0 pp | Block | +0.0 pp | Block | +0.0 pp | Bot |
| b16_rcast_once | +0.0 pp | Block | +0.0 pp | Block | +0.0 pp | Bot |
| b16_b_once_repay | +0.0 pp | Block | +0.0 pp | Block | +0.0 pp | Bot |
| d20_stack | +0.0 pp | Block | +0.0 pp | Block | +0.0 pp | Bot |
| d20_reselect | +0.0 pp | Block | +0.0 pp | Block | +0.0 pp | Bot |
| d20_cover | +0.0 pp | Block | +0.0 pp | Block | +0.0 pp | Bot |
| d20_stack_pen | +0.0 pp | Block | +0.0 pp | Block | +0.0 pp | Bot |
| d20_reselect_pen | +0.0 pp | Block | +0.0 pp | Block | +0.0 pp | Bot |
| d20_cover_pen | +0.0 pp | Block | +0.0 pp | Block | +0.0 pp | Bot |
| d20_ap4 | -4.7 pp | Node | -6.2 pp | Node | +3.1 pp | Burned |
| oc_all_a | -1.6 pp | Frozen | +0.0 pp | Block | +0.0 pp | Bot |
| oc_all_b | -1.6 pp | Frozen | +0.0 pp | Block | +0.0 pp | Bot |
| oc_dur | +0.0 pp | Block | +0.0 pp | Block | +0.0 pp | Bot |
| oc_dur4 | +0.0 pp | Block | +0.0 pp | Block | +0.0 pp | Bot |
| oc_sj | +0.0 pp | Block | +0.0 pp | Block | +0.0 pp | Bot |
| oc_dur_pen | +0.0 pp | Block | -7.8 pp | Forked | -4.7 pp | Burned |
| oc_sj_pen | +0.0 pp | Block | -7.8 pp | Forked | -4.7 pp | Burned |
| oc_burn_dur | +0.0 pp | Block | +0.0 pp | Block | +0.0 pp | Bot |
| shell_12c | +3.1 pp | Forked | +7.8 pp | Forked | +3.1 pp | Encrypted |
| shell_12m | +3.1 pp | Forked | +7.8 pp | Forked | +3.1 pp | Encrypted |
| shell_8c | -1.6 pp | Compressed | +6.2 pp | Forked | -1.6 pp | Burned |
| shell_6c | -1.6 pp | Compressed | +4.7 pp | Forked | -1.6 pp | Burned |
| shell_12mit | -1.6 pp | Compressed | +6.2 pp | Forked | -1.6 pp | Burned |
| shell_4c | -1.6 pp | Compressed | +3.1 pp | Forked | -1.6 pp | Compressed |

Control win rate by type (current, greedy copy, gated cells): Block 0.750, Bot 0.781, Burned 0.312, Compressed 0.219, Encrypted 0.359, Forked 0.125, Frozen 0.844, Gas 0.125, Glitched 0.578, Mined 0.586, Node 0.625, Shard 0.742, Staked 0.500.

Control win rate by type (current, bank copy, gated cells): Block 0.609, Bot 0.797, Burned 0.391, Compressed 0.219, Encrypted 0.359, Forked 0.266, Frozen 0.859, Gas 0.102, Glitched 0.531, Mined 0.570, Node 0.672, Shard 0.734, Staked 0.492.

Species per type: Block blockwyrm, Bot kitsauto, Burned cinislug, Compressed humpacked, Encrypted keyper, Forked forkrook, Frozen gilarime, Gas balloom/deghoul, Glitched kreechank, Mined kodiax/minefolk, Node validape, Shard crackett/marrowhead, Staked hopoch/rattlestake.

### D-32 acceptance (late 2v2 median >= 3, no M4 stall)

| arm | package | late 2v2 median | late 2v2 k2 | any stall cell | stall cells |
|---|---|---|---|---|---|
| off | current | 2.0 | 162 | no | - |
| off | decided | 2.0 | 162 | no | - |
| shell_12c | current | 2.0 | 150 | yes | 1v1 late |
| shell_12c | decided | 2.0 | 150 | yes | 1v1 late |
| shell_12m | current | 2.0 | 150 | yes | 1v1 late |
| shell_12m | decided | 2.0 | 150 | yes | 1v1 late |
| shell_8c | current | 2.0 | 152 | no | - |
| shell_8c | decided | 2.0 | 152 | no | - |
| shell_6c | current | 2.0 | 154 | no | - |
| shell_6c | decided | 2.0 | 154 | no | - |
| shell_12mit | current | 2.0 | 150 | no | - |
| shell_12mit | decided | 2.0 | 150 | no | - |
| shell_4c | current | 2.0 | 162 | no | - |
| shell_4c | decided | 2.0 | 162 | no | - |

### Arms that pass every gate in every package and are not inert

- D-16: b16_r (inert: none)
- D-20: d20_stack, d20_reselect, d20_cover, d20_stack_pen, d20_reselect_pen, d20_cover_pen, d20_ap4
- D-25: oc_dur_pen, oc_sj_pen, oc_burn_dur (inert: oc_dur, oc_dur4, oc_sj)
- D-32 acceptance met: none

