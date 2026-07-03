# Simple Vs Time Decay Comparison

Experimental diagnostics comparing equal-weight and exponential rolling features.

- teams compared: `193`
- teams with changed goals-for feature: `155`
- average time-decay form effective matches: `5.296`

## Biggest Goals-For Changes

| team_name | delta_goals_for_per_match | simple_prior_matches | time_decay_prior_matches | time_decay_form_effective_matches | time_decay_mean_match_age_days_weighted | index_score_confidence |
| --- | --- | --- | --- | --- | --- | --- |
| Lithuania | 1.3333 | 3 | 3 | 1.0000 | 71.0000 | 0.6065 |
| Montserrat | -1.0000 | 2 | 2 | 1.0000 | 549.2898 | 0.4669 |
| Albania | 0.9974 | 5 | 9 | 4.1068 | 365.3554 | 0.8918 |
| Tunisia | 0.9176 | 5 | 12 | 11.0193 | 145.4960 | 0.9110 |
| Ghana | 0.8786 | 5 | 12 | 9.5163 | 198.8090 | 0.8823 |
| Argentina | -0.8637 | 5 | 12 | 9.1252 | 213.6491 | 0.9068 |
| Austria | 0.8267 | 5 | 12 | 9.8498 | 232.3833 | 0.9290 |
| Belarus | -0.8061 | 3 | 3 | 1.1375 | 274.7571 | 0.5891 |
| Germany | -0.7394 | 5 | 12 | 9.5975 | 198.3918 | 0.9284 |
| England | 0.6321 | 5 | 12 | 9.5567 | 200.9033 | 0.9179 |
| Czech Republic | -0.6062 | 5 | 12 | 9.6053 | 197.3058 | 0.9328 |
| Senegal | 0.5925 | 5 | 12 | 11.3584 | 131.3327 | 0.9256 |
| Netherlands | 0.5773 | 5 | 12 | 9.5739 | 199.6793 | 0.9281 |
| Guyana | -0.5257 | 3 | 3 | 1.3395 | 316.9314 | 0.4803 |
| Morocco | -0.5024 | 5 | 12 | 11.2601 | 112.2134 | 0.9199 |

## Biggest Goals-Against Changes

| team_name | delta_goals_against_per_match | simple_prior_matches | time_decay_prior_matches | time_decay_form_effective_matches | time_decay_mean_match_age_days_weighted | index_score_confidence |
| --- | --- | --- | --- | --- | --- | --- |
| Grenada | -3.2888 | 3 | 3 | 1.2233 | 238.1967 | 0.5484 |
| Guyana | -2.6242 | 3 | 3 | 1.3395 | 316.9314 | 0.4803 |
| Armenia | 2.4116 | 5 | 8 | 1.4322 | 460.6323 | 0.6509 |
| Moldova | 2.0684 | 3 | 3 | 1.2985 | 399.2242 | 0.5820 |
| Tahiti | 2.0000 | 2 | 2 | 1.0000 | 248.5685 | 0.4352 |
| Liechtenstein | 1.9660 | 5 | 6 | 1.9464 | 355.0686 | 0.6806 |
| Belarus | -1.2687 | 3 | 3 | 1.1375 | 274.7571 | 0.5891 |
| Congo | -1.0376 | 4 | 4 | 2.6782 | 269.5211 | 0.6656 |
| Malaysia | -0.8381 | 4 | 4 | 2.4130 | 224.7375 | 0.6397 |
| Puerto Rico | 0.8187 | 3 | 3 | 1.9824 | 414.9462 | 0.5759 |
| Honduras | 0.7914 | 5 | 12 | 7.4182 | 436.5288 | 0.8563 |
| Ghana | -0.7706 | 5 | 12 | 9.5163 | 198.8090 | 0.8823 |
| Venezuela | 0.7630 | 5 | 12 | 8.8308 | 234.1473 | 0.8754 |
| Cyprus | -0.7360 | 5 | 9 | 2.9208 | 343.8620 | 0.8222 |
| Lesotho | 0.6949 | 5 | 6 | 3.4682 | 356.2141 | 0.6916 |

## Biggest xG Diff Changes

| team_name | delta_xg_diff_per_match | simple_prior_matches | time_decay_prior_matches | time_decay_form_effective_matches | time_decay_mean_match_age_days_weighted | index_score_confidence |
| --- | --- | --- | --- | --- | --- | --- |
| Curacao | -1.6981 | 5 | 12 | 9.8368 | 194.2135 | 0.9060 |
| Norway | 1.5709 | 5 | 12 | 9.5989 | 198.7910 | 0.9176 |
| England | 1.3421 | 5 | 12 | 9.5567 | 200.9033 | 0.9179 |
| France | -1.1452 | 5 | 12 | 9.5730 | 199.9188 | 0.9281 |
| Ukraine | 1.1088 | 5 | 12 | 7.1861 | 385.4729 | 0.8935 |
| Senegal | 1.1051 | 5 | 12 | 11.3584 | 131.3327 | 0.9256 |
| Chile | 0.9791 | 5 | 12 | 7.0688 | 270.2915 | 0.9018 |
| Serbia | 0.8089 | 5 | 12 | 6.6696 | 273.2987 | 0.9076 |
| Congo DR | -0.7428 | 5 | 12 | 11.0608 | 146.2627 | 0.8852 |
| Netherlands | 0.7039 | 5 | 12 | 9.5739 | 199.6793 | 0.9281 |
| South Africa | -0.6964 | 5 | 12 | 10.8097 | 154.5194 | 0.9093 |
| Austria | 0.5896 | 5 | 12 | 9.8498 | 232.3833 | 0.9290 |
| Algeria | 0.5842 | 5 | 12 | 11.3573 | 162.4395 | 0.9200 |
| Jamaica | -0.5839 | 5 | 12 | 4.7274 | 415.1069 | 0.8707 |
| Tunisia | -0.5764 | 5 | 12 | 11.0193 | 145.4960 | 0.9110 |

## Lowest Time-Decay Effective Samples

| team_name | time_decay_form_effective_matches | simple_prior_matches | time_decay_prior_matches | time_decay_mean_match_age_days_weighted | index_score_confidence |
| --- | --- | --- | --- | --- | --- |
| Eritrea | 0.0000 | 0 | 0 |  | 0.0000 |
| Belize | 0.0000 | 0 | 0 |  | 0.0000 |
| Samoa | 0.0000 | 0 | 0 |  | 0.0000 |
| Fiji | 0.0000 | 1 | 1 |  | 0.0000 |
| Solomon Islands | 0.0000 | 1 | 1 | 811.0000 | 0.2558 |
| Papua New Guinea | 0.0000 | 0 | 0 |  | 0.0000 |
| Maldives | 0.0000 | 0 | 0 |  | 0.0000 |
| Sri Lanka | 0.0000 | 0 | 0 |  | 0.0000 |
| Nepal | 0.0000 | 0 | 0 |  | 0.0000 |
| Libya | 1.0000 | 4 | 4 | 741.1835 | 0.5430 |
| Philippines | 1.0000 | 1 | 1 | 5.0000 | 0.4136 |
| Singapore | 1.0000 | 1 | 1 | 203.0000 | 0.3664 |
| Myanmar | 1.0000 | 1 | 1 | 203.0000 | 0.4364 |
| Afghanistan | 1.0000 | 1 | 1 | 203.0000 | 0.4364 |
| St. Kitts and Nevis | 1.0000 | 1 | 1 | 12.0000 | 0.4817 |
