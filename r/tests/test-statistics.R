# The statistics, held to figures that other packages give for the same
# numbers. validation/check.R works those figures out again with irr, psych,
# equivalence and BlandAltmanLeh; here they are written down, so that this
# test needs none of them.

library(opentests)

near <- function(ours, expected, tolerance = 1e-9) {
  stopifnot(length(ours) == length(expected))
  stopifnot(all(abs(unlist(ours) - expected) < tolerance))
}
fails <- function(expression, with) {
  message <- tryCatch({
    expression
    NA_character_
  }, error = function(e) conditionMessage(e))
  if (is.na(message) || !grepl(with, message, fixed = TRUE)) {
    stop(sprintf("expected an error with '%s' and got: %s", with, message))
  }
}

first <- c(0.42, 0.15, 0.73, -0.10, 0.55, 0.31, 0.88, 0.02, 0.47, 0.64, 0.25, 0.39)
second <- c(0.50, 0.05, 0.61, 0.08, 0.49, 0.44, 0.79, -0.06, 0.58, 0.52, 0.33, 0.30)

# --- icc ------------------------------------------------------------------

result <- icc(first, second)
stopifnot(identical(result$type, c("agreement", "consistency")), all(result$n == 12))
near(result[1, c("icc", "lower", "upper")], c(0.9208559467, 0.7484954240, 0.9765892808))
near(result[2, c("icc", "lower", "upper")], c(0.9145781784, 0.7316251587, 0.9746375661))

# The table of Shrout & Fleiss (1979), whose paper prints .29 and .71.
shrout_fleiss <- matrix(c(
  9, 2, 5, 8,
  6, 1, 3, 2,
  8, 4, 6, 8,
  7, 1, 2, 6,
  10, 5, 6, 9,
  6, 2, 4, 7
), ncol = 4, byrow = TRUE)
result <- opentests:::icc_matrix(shrout_fleiss)
stopifnot(identical(round(result$icc, 2), c(0.29, 0.71)))
near(result[1, c("lower", "upper")], c(0.0187865, 0.761084), 1e-6)
near(result[2, c("lower", "upper")], c(0.3424648, 0.945858), 1e-6)

# A shift that is the same for everyone lowers the agreement and leaves the
# consistency as it was.
shifted <- icc(first, second + 0.5)
stopifnot(shifted$icc[1] < icc(first, second)$icc[1] - 0.2)
near(shifted$icc[2], icc(first, second)$icc[2])

# The order of the two measurements does not matter.
near(icc(second, first)$icc, icc(first, second)$icc)

# A pair with a missing value is left out; too few people give no figure.
with_gap <- icc(c(first, NA, 1), c(second, 1, NA))
stopifnot(all(with_gap$n == 12))
near(with_gap$icc, icc(first, second)$icc)
few <- icc(c(1, 2), c(1, 3))
stopifnot(all(few$n == 2), all(is.na(few$icc)))

# The same numbers twice agree perfectly, and no interval is made up.
same <- icc(first, first)
near(same$icc, c(1, 1))
stopifnot(all(is.na(same$lower)), all(is.na(same$upper)))

# --- limits of agreement --------------------------------------------------

result <- limits_of_agreement(first, second)
stopifnot(result$n == 12)
near(result[c("bias", "sd", "lower_limit", "upper_limit")],
     c(-0.006666666667, 0.1122767144, -0.226729027, 0.2133956936))
near(result[c("bias_lower", "bias_upper")], c(-0.07800388762, 0.06467055428))
# The intervals of the limits are this package's own figures: no other
# package at hand has the formula of 1999. validation/check.R shows that
# they hold the true limit about as often as they say.
near(result[c("lower_limit_lower", "lower_limit_upper", "upper_limit_lower", "upper_limit_upper")],
     c(-0.3522383108, -0.1012197432, 0.08788640984, 0.3389049774))
# The interval of a limit lies around it, the same width for both limits.
stopifnot(result$lower_limit_lower < result$lower_limit, result$lower_limit < result$lower_limit_upper)
near(result$lower_limit_upper - result$lower_limit_lower,
     result$upper_limit_upper - result$upper_limit_lower)
# The differences are the second minus the first.
near(limits_of_agreement(first, first + 1)$bias, 1)
near(limits_of_agreement(second, first)$bias, 0.006666666667)
stopifnot(is.na(limits_of_agreement(1, 2)$bias))

# --- equivalence test -----------------------------------------------------

result <- equivalence_test(first, second, margin = 0.1)
near(result[c("difference", "lower", "upper", "p")],
     c(-0.006666666667, -0.06487397966, 0.05154064633, 0.007490508859))
near(result[c("t_low", "t_high", "df")], c(2.879636729, -3.291013405, 11))
stopifnot(isTRUE(result$equivalent), result$margin_low == -0.1, result$margin_high == 0.1)

# Equivalent exactly when the interval lies inside the margin.
for (margin in c(0.03, 0.05, 0.06, 0.07, 0.2)) {
  result <- equivalence_test(first, second, margin = margin)
  inside <- result$lower > -margin && result$upper < margin
  stopifnot(identical(result$equivalent, inside))
}
# A margin with two ends, and one that the difference lies outside of.
near(equivalence_test(first, second, margin = c(-0.1, 0.1))$p, 0.007490508859)
stopifnot(!equivalence_test(first, second + 0.3, margin = 0.1)$equivalent)
stopifnot(equivalence_test(first, second + 0.3, margin = c(0.2, 0.4))$equivalent)

# Every pair with the same difference: it is given as it is.
same <- equivalence_test(c(0, 0, 0), c(0.1, 0.1, 0.1), margin = 0.15)
stopifnot(same$n == 3, same$difference == 0.1, same$lower == 0.1, same$upper == 0.1, same$df == 2)
stopifnot(same$p == 0, isTRUE(same$equivalent), is.na(same$t_low), is.na(same$t_high))
outside <- equivalence_test(c(0, 0, 0), c(0.1, 0.1, 0.1), margin = 0.05)
stopifnot(outside$p == 1, identical(outside$equivalent, FALSE), outside$difference == 0.1)
on_the_edge <- equivalence_test(c(0, 0, 0), c(0.5, 0.5, 0.5), margin = 0.5)
stopifnot(identical(on_the_edge$equivalent, FALSE))
fails(equivalence_test(first, second), "Give the margin")
fails(equivalence_test(first, second, margin = -0.1), "above zero")
fails(equivalence_test(first, second, margin = c(0.1, -0.1)), "lower one first")
fails(equivalence_test(first, second[-1], margin = 0.1), "go in pairs")
fails(equivalence_test(first, as.character(second), margin = 0.1), "are numbers")

# --- split-half reliability -----------------------------------------------

result <- split_half(first, second)
near(result[c("r", "reliability", "lower", "upper")],
     c(0.9215948376, 0.95919787, 0.8492870639, 0.9889537431))
near(result$r, stats::cor(first, second))
near(result$reliability, 2 * result$r / (1 + result$r))
stopifnot(result$n == 12)

# A correlation of one half gives two thirds.
half <- c(1, 2, 3, 4, 5, 6)
other <- c(2, 1, 4, 3, 6, 5)
near(split_half(half, other)$reliability, 2 * stats::cor(half, other) / (1 + stats::cor(half, other)))
# Three sessions give a figure and no interval; two give none; neither does
# a half that does not vary.
three <- split_half(c(1, 2, 3), c(1, 3, 2))
stopifnot(!is.na(three$reliability), is.na(three$lower))
stopifnot(is.na(split_half(c(1, 2), c(1, 2))$reliability))
stopifnot(is.na(split_half(c(1, 1, 1, 1), c(1, 2, 3, 4))$reliability))

# For each test of an IAT export, with the sessions that are not valid left
# out because they have no half scores.
sessions <- data.frame(
  test_id = rep(c("b", "a"), each = 7),
  response_input = rep(c("touch", "keyboard"), 7),
  d_odd = c(first[1:6], NA, first[7:12], NA),
  d_even = c(second[1:6], NA, second[7:12], NA),
  stringsAsFactors = FALSE
)
by_test <- iat_split_half(sessions)
stopifnot(identical(by_test$test_id, c("a", "b")), all(by_test$n == 6))
near(by_test$reliability[2], split_half(first[1:6], second[1:6])$reliability)
near(by_test$reliability[1], split_half(first[7:12], second[7:12])$reliability)
by_both <- iat_split_half(sessions, by = c("test_id", "response_input"))
stopifnot(nrow(by_both) == 4, identical(names(by_both)[1:2], c("test_id", "response_input")))
# Two groups whose values, written one after the other, read the same.
run_together <- data.frame(
  test_id = rep(c("a.b", "a"), each = 3), time_point = rep(c("c", "b.c"), each = 3),
  d_odd = c(0.1, 0.5, 0.3, 0.2, 0.6, 0.4), d_even = c(0.2, 0.4, 0.3, 0.1, 0.7, 0.5)
)
apart <- iat_split_half(run_together, by = c("test_id", "time_point"))
stopifnot(nrow(apart) == 2, all(apart$n == 3))
stopifnot(identical(apart$test_id, c("a", "a.b")), identical(apart$time_point, c("b.c", "c")))
# More than nine values in a column keep their order.
many <- data.frame(test_id = rep(sprintf("t%02d", 1:11), each = 3), d_odd = runif(33), d_even = runif(33))
stopifnot(identical(iat_split_half(many)$test_id, sprintf("t%02d", 1:11)))
fails(iat_split_half(data.frame(test_id = "a")), "d_odd")
fails(iat_split_half(sessions, by = "time_point"), "no column 'time_point'")

cat("test-statistics: all passed\n")
