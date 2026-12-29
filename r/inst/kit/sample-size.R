# How many participants? For each size of a study, many simulated studies
# are run through the analysis, and two things are counted:
#
# - power: in how many of them the equivalence test finds the two ways of
#   answering equivalent, when in truth they differ by `true_difference`;
# - precision: how wide the 95% interval of the retest agreement is.
#
# The answer is only as good as the figures below. Take them from the
# literature on the test and the population of the study, and say in the
# preregistration where each comes from. The defaults of
# simulate_iat_study() are round figures of the size reported for the IAT
# (Greenwald et al., 2022: internal consistency .80, test-retest .50), not
# figures for any one test.
#
#     Rscript sample-size.R

library(opentests)

sizes <- c(40, 60, 80, 100, 150, 200)   # participants who start the study
margin <- 0.15                          # as in the preregistration
alpha <- 0.05
true_difference <- 0                    # touch minus keyboard, in truth
studies <- 1000                         # simulated studies for each size

set.seed(1)
cat(sprintf(
  "Margin %s, alpha %s, true difference %s, %d simulated studies for each size\n\n",
  margin, alpha, true_difference, studies
))
cat("participants  complete pairs  power  width of the retest interval\n")
for (n in sizes) {
  results <- replicate(studies, {
    sessions <- simulate_iat_study(n, condition_shift = true_difference)
    at_first <- sessions[sessions$time_point == "1", ]
    conditions <- suppressMessages(
      pair_sessions(at_first, by = "response_input", levels = c("keyboard", "touch"))
    )
    touch <- sessions[sessions$response_input == "touch", ]
    retest <- suppressMessages(pair_sessions(touch, by = "time_point", levels = c("1", "2")))
    agreement <- icc(retest$first, retest$second)[1, ]
    c(
      pairs = nrow(conditions),
      equivalent = equivalence_test(conditions$first, conditions$second, margin, alpha)$equivalent,
      width = agreement$upper - agreement$lower
    )
  })
  cat(sprintf(
    "%12d  %14.0f  %4.0f%%  %.2f\n",
    n, mean(results["pairs", ]), 100 * mean(results["equivalent", ]), mean(results["width", ])
  ))
}
cat("\nComplete pairs are fewer than participants: some sessions do not take place and some are not valid.\n")
