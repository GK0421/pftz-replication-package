* Stata companion for PPML long-window and wild-cluster bootstrap.
* Run from the replication-package root, e.g.:
*   stata -b do code/06_ppml_and_boottest.do
clear all
set more off
capture log close
log using "output/logs/06_ppml_and_boottest.log", replace text

import delimited "data/derived/panel_clean.csv", clear varnames(1) encoding("utf-8")
keep if 批次组 != "2019批"
keep if 行业首字母 == "C"

* Long-window PPML (Table 11, column 3)
capture noisily ppmlhdfe ov_raw_w tx, absorb(stkcd6 cy own_yr) cluster(city_y) keepsingletons
di "ppml_long_rc=" _rc
estimates store ppml_long

* Short-window LPM baseline (Table 5) and wild-cluster bootstrap
keep if year <= 2019
capture noisily reghdfe pos_ov tx, absorb(stkcd6 cy own_yr) cluster(city_y)
di "reghdfe_lpm_rc=" _rc
capture noisily boottest tx, cluster(city_y) reps(999) seed(2026)
local btrc = _rc
di "boottest_rc=" `btrc'
if `btrc' != 0 {
    display as error "boottest could not impose the null with multiple absorbed FE in this Stata build."
    display as error "The LPM coefficient above is reproduced; use R fwildclusterboot::boottest for the wild p-value."
}

log close
