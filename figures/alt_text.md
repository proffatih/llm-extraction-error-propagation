# Figure alt-text (Cambridge accessibility requirement)

## fig1_schematic

A three-column diagram. On the left, a grid representing the arm-level data-extraction table: four study rows and six columns headed m1, s1, n1, m2, s2 and n2, with four cells shaded to show where errors strike. Arrows lead from the table to four boxes in the centre, one per error family: wrong value in the wrong place (transcription slip, arm reversal); wrong dispersion (a standard deviation read as a standard error, off by a factor of the square root of n); wrong value systematically (one-sided misread, prominence selection); and no value at all (non-extraction, at random or size-related). Arrows continue to four boxes on the right listing what the review reports and what a 10 percent extraction error rate does to each: the pooled effect shifts by at most 0.05 standardised mean difference units; confidence-interval coverage falls to between 81 and 94 percent; heterogeneity is inflated by up to 27 percentage points; and the small-study test yields up to 29 percent false positives. A vertical arrow beside the right-hand column is labelled 'breaks sooner', pointing from the pooled effect at the top down to the small-study test at the bottom.

## fig2_divergence

Two line charts against data-extraction error rate from 0 to 30 percent. Panel a, absolute bias in the pooled standardised mean difference, stays below or near the 0.05 tolerance line for every error mechanism except the one-sided systematic misread. Panel b, bias in I-squared, rises steeply and crosses the 5-percentage-point tolerance almost immediately: transcription slips inflate I-squared by about 27 points at a 10 percent error rate and prominence selection by about 19 points, while the same mechanisms leave the pooled effect almost unchanged.

## fig3_egger_false_positive

Line chart of the Egger small-study-effects test rejection rate against data-extraction error rate, where the simulated literature contains no publication bias at all, so the correct rate is 5 percent. Six of the seven mechanisms stay flat at about 6 percent. Transcription slips are the exception: the rejection rate climbs to about 20 percent at a 5 percent error rate and to about 38 percent at a 30 percent error rate, so random extraction noise is mistaken for funnel-plot asymmetry.

## fig4_coverage_vs_k

Line chart of 95 percent confidence interval coverage against the number of studies in the review (10, 25 and 50), all at a fixed 10 percent extraction error rate. Coverage for the random and size-related non-extraction mechanisms and for the dispersion misread stays near the nominal 95 percent and improves slightly with more studies. For the one-sided systematic misread coverage falls from about 91 percent at 10 studies to about 81 percent at 50 studies, and for arm reversal from about 92 to about 84 percent: adding studies narrows the interval around a biased estimate and makes coverage worse, not better.

## fig5_tolerance_heatmap

Heatmap with seven error mechanisms as rows and five reported quantities as columns, each cell giving the largest data-extraction error rate at which that quantity still meets its pre-specified accuracy criterion, worst case over review sizes. The pooled-effect column is the most tolerant, at 10 to 30 percent. The heterogeneity, coverage and small-study-test columns are far less tolerant, mostly under 2.5 to 5 percent. The two non-extraction rows are light across the board, tolerating error rates of 10 percent or more on every criterion.

## fig6_real_data_flips

Three panels, one per published meta-analysis, showing the percentage of corrupted extraction draws in which the review's statistical conclusion reverses, against extraction error rate. For the stroke-unit review, whose clean result is borderline at p equals 0.041 with 9 studies, a one-sided misread reverses the conclusion in about 35 percent of draws at only a 5 percent error rate. The asthma review with 13 studies is intermediate. The elevated-carbon-dioxide review with 102 studies and p below 0.001 almost never reverses. Fragility tracks how close the clean result sits to the significance threshold, not the error rate alone.

