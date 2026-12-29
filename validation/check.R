# The statistics of this package, held against packages written by other
# people. Run from the top folder of the repository, with this package and
# the four others installed:
#
#     Rscript validation/check.R > validation/results.txt
#
# irr (Gamer, Lemon, Fellows & Singh), psych (Revelle), equivalence
# (Robinson) and BlandAltmanLeh (Lehnert) are needed for this check only:
# the package itself does not use them.

library(opentests)

report <- function(what, ours, theirs) {
  difference <- max(abs(ours - theirs))
  cat(sprintf("%-58s largest difference %.1e\n", what, difference))
  invisible(difference)
}
versions <- vapply(
  c("opentests", "irr", "psych", "equivalence", "BlandAltmanLeh"),
  function(package) as.character(utils::packageVersion(package)), character(1)
)
cat(R.version.string, "\n")
cat(paste(names(versions), versions, collapse = ", "), "\n\n")

# --- The pairs the package's own tests use -------------------------------

first <- c(0.42, 0.15, 0.73, -0.10, 0.55, 0.31, 0.88, 0.02, 0.47, 0.64, 0.25, 0.39)
second <- c(0.50, 0.05, 0.61, 0.08, 0.49, 0.44, 0.79, -0.06, 0.58, 0.52, 0.33, 0.30)

cat("The twelve pairs of tests/test-statistics.R\n")
ours <- icc(first, second)
print(ours, digits = 10)
agreement <- irr::icc(cbind(first, second), model = "twoway", type = "agreement", unit = "single")
consistency <- irr::icc(cbind(first, second), model = "twoway", type = "consistency", unit = "single")
report("icc, agreement, against irr",
       unlist(ours[1, c("icc", "lower", "upper")]),
       c(agreement$value, agreement$lbound, agreement$ubound))
report("icc, consistency, against irr",
       unlist(ours[2, c("icc", "lower", "upper")]),
       c(consistency$value, consistency$lbound, consistency$ubound))

ours <- limits_of_agreement(first, second)
print(ours, digits = 10)
theirs <- BlandAltmanLeh::bland.altman.stats(second, first)
report("limits of agreement, against BlandAltmanLeh",
       unlist(ours[c("bias", "lower_limit", "upper_limit")]),
       c(theirs$mean.diffs, theirs$lower.limit, theirs$upper.limit))

ours <- equivalence_test(first, second, margin = 0.1)
print(ours, digits = 10)
theirs <- equivalence::tost(second, first, epsilon = 0.1, paired = TRUE, conf.level = 0.95)
report("equivalence test, against equivalence",
       unlist(ours[c("difference", "lower", "upper", "p")]),
       c(theirs$estimate, theirs$tost.interval, theirs$tost.p.value))

print(split_half(first, second), digits = 10)
cat("\n")

# --- The table of Shrout & Fleiss (1979): six targets, four judges -------

shrout_fleiss <- matrix(c(
  9, 2, 5, 8,
  6, 1, 3, 2,
  8, 4, 6, 8,
  7, 1, 2, 6,
  10, 5, 6, 9,
  6, 2, 4, 7
), ncol = 4, byrow = TRUE)
cat("Shrout & Fleiss (1979), whose paper gives ICC(2,1) = .29 and ICC(3,1) = .71\n")
ours <- opentests:::icc_matrix(shrout_fleiss)
print(ours, digits = 6)
theirs <- psych::ICC(shrout_fleiss, lmer = FALSE)$results
report("icc of four measurements, against psych",
       c(unlist(ours[1, c("icc", "lower", "upper")]), unlist(ours[2, c("icc", "lower", "upper")])),
       c(unlist(theirs[2, c("ICC", "lower bound", "upper bound")]),
         unlist(theirs[3, c("ICC", "lower bound", "upper bound")])))
cat("\n")

# --- Two thousand samples of pairs ---------------------------------------

set.seed(20261229)
worst <- c(agreement = 0, consistency = 0, psych = 0, limits = 0, equivalence = 0)
for (round in 1:2000) {
  n <- sample(5:80, 1)
  true <- stats::rnorm(n, 0.3, 0.4)
  a <- true + stats::rnorm(n, 0, stats::runif(1, 0.05, 0.6))
  b <- true + stats::runif(1, -0.3, 0.3) + stats::rnorm(n, 0, stats::runif(1, 0.05, 0.6))
  margin <- stats::runif(1, 0.05, 0.5)

  ours <- icc(a, b)
  for (type in c("agreement", "consistency")) {
    theirs <- irr::icc(cbind(a, b), model = "twoway", type = type, unit = "single")
    worst[type] <- max(worst[type], abs(
      unlist(ours[ours$type == type, c("icc", "lower", "upper")]) -
        c(theirs$value, theirs$lbound, theirs$ubound)
    ))
  }
  if (round <= 200) {
    theirs <- psych::ICC(cbind(a, b), lmer = FALSE)$results
    worst["psych"] <- max(worst["psych"], abs(
      c(unlist(ours[1, c("icc", "lower", "upper")]), unlist(ours[2, c("icc", "lower", "upper")])) -
        c(unlist(theirs[2, c("ICC", "lower bound", "upper bound")]),
          unlist(theirs[3, c("ICC", "lower bound", "upper bound")]))
    ))
  }

  ours <- limits_of_agreement(a, b)
  theirs <- BlandAltmanLeh::bland.altman.stats(b, a)
  worst["limits"] <- max(worst["limits"], abs(
    unlist(ours[c("bias", "lower_limit", "upper_limit")]) -
      c(theirs$mean.diffs, theirs$lower.limit, theirs$upper.limit)
  ))

  ours <- equivalence_test(a, b, margin = margin)
  theirs <- equivalence::tost(b, a, epsilon = margin, paired = TRUE, conf.level = 0.95)
  worst["equivalence"] <- max(worst["equivalence"], abs(
    unlist(ours[c("difference", "lower", "upper", "p")]) -
      c(theirs$estimate, theirs$tost.interval, theirs$tost.p.value)
  ))
}
cat("2,000 samples of 5 to 80 pairs, with a shift and noise drawn at random\n")
cat(sprintf("%-58s largest difference %.1e\n", "icc, agreement, against irr", worst["agreement"]))
cat(sprintf("%-58s largest difference %.1e\n", "icc, consistency, against irr", worst["consistency"]))
cat(sprintf("%-58s largest difference %.1e\n", "icc, both, against psych (the first 200 samples)", worst["psych"]))
cat(sprintf("%-58s largest difference %.1e\n", "limits of agreement, against BlandAltmanLeh", worst["limits"]))
cat(sprintf("%-58s largest difference %.1e\n", "equivalence test, against equivalence", worst["equivalence"]))
cat("\n")

# --- The intervals of the limits of agreement ----------------------------
# No package at hand works them out by the formula of Bland & Altman (1999),
# so they are checked by what they promise: over many samples, an interval
# of 95% should hold the true limit about 95 times in 100.

set.seed(20261229)
cat("How often the 95% interval of the upper limit holds the true limit, in 20,000 samples\n")
for (n in c(10, 30, 100)) {
  true_limit <- 0.05 + 1.96 * 0.3
  held <- replicate(20000, {
    difference <- stats::rnorm(n, 0.05, 0.3)
    limits <- limits_of_agreement(rep(0, n), difference)
    limits$upper_limit_lower <= true_limit && true_limit <= limits$upper_limit_upper
  })
  cat(sprintf("  %3d pairs: %.1f%%\n", n, 100 * mean(held)))
}
