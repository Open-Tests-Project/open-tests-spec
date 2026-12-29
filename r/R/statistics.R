#' Split-half reliability
#'
#' Correlates the scores of the two halves of a test over the sessions and
#' steps the correlation up to the full length of the test with the
#' Spearman-Brown formula, 2r / (1 + r).
#'
#' The halves are the ones the app made. For the Implicit Association Test
#' they are the odd-numbered and the even-numbered trials of each scored
#' block (`d_odd` and `d_even` in the sessions table). Other ways of
#' splitting a test give somewhat different figures, so a report should say
#' which split was used.
#'
#' The interval is that of the correlation, by Fisher's transformation,
#' stepped up in the same way.
#'
#' @param first,second The scores of the two halves, one pair for each
#'   session. A pair with a missing score is left out.
#' @param conf_level The level of the confidence interval.
#'
#' @return A data frame with one row: the number of sessions `n`, the
#'   correlation of the halves `r`, the `reliability` and the limits of its
#'   interval, `lower` and `upper`. The figures are `NA` with fewer than
#'   three sessions or when a half does not vary; the interval needs four.
#' @references
#' Parsons, S., Kruijt, A.-W., & Fox, E. (2019). Psychological science needs
#' a standard practice of reporting the reliability of cognitive-behavioral
#' measurements. *Advances in Methods and Practices in Psychological
#' Science, 2*(4), 378-395. \doi{10.1177/2515245919879695}
#' @seealso [iat_split_half()]
#' @examples
#' odd  <- c(0.42, 0.15, 0.73, -0.10, 0.55, 0.31, 0.88, 0.02)
#' even <- c(0.50, 0.05, 0.61,  0.08, 0.49, 0.44, 0.79, -0.06)
#' split_half(odd, even)
#' @export
split_half <- function(first, second, conf_level = 0.95) {
  pairs <- complete_pairs(first, second)
  check_level(conf_level)
  n <- nrow(pairs)
  result <- data.frame(
    n = n, r = NA_real_, reliability = NA_real_,
    lower = NA_real_, upper = NA_real_
  )
  if (n < 3L || stats::sd(pairs$first) == 0 || stats::sd(pairs$second) == 0) {
    return(result)
  }
  step_up <- function(r) 2 * r / (1 + r)
  r <- stats::cor(pairs$first, pairs$second)
  result$r <- r
  result$reliability <- step_up(r)
  if (n >= 4L) {
    half_width <- stats::qnorm(1 - (1 - conf_level) / 2) / sqrt(n - 3)
    result$lower <- step_up(tanh(atanh(r) - half_width))
    result$upper <- step_up(tanh(atanh(r) + half_width))
  }
  result
}

#' Split-half reliability of the Implicit Association Test, for each test
#'
#' Works out [split_half()] from the half scores in the sessions table of an
#' IAT export, `d_odd` and `d_even`, separately for each test. Sessions that
#' are not valid have no half scores and do not count.
#'
#' @param sessions The sessions table of an IAT export.
#' @param by The columns that tell apart the groups to work it out for.
#'   Add `"response_input"` or `"time_point"` to have it for each way of
#'   answering or each time point.
#' @inheritParams split_half
#'
#' @return A data frame with one row for each group: the columns of `by`,
#'   then what [split_half()] gives.
#' @examples
#' sessions <- data.frame(
#'   test_id = "gender-career",
#'   d_odd   = c(0.42, 0.15, 0.73, -0.10, 0.55, 0.31, 0.88, 0.02),
#'   d_even  = c(0.50, 0.05, 0.61,  0.08, 0.49, 0.44, 0.79, -0.06)
#' )
#' iat_split_half(sessions)
#' @export
iat_split_half <- function(sessions, by = "test_id", conf_level = 0.95) {
  if (!is.data.frame(sessions) || !all(c("d_odd", "d_even") %in% names(sessions))) {
    stop("'sessions' is the sessions table of an IAT export, with the columns 'd_odd' and 'd_even'.", call. = FALSE)
  }
  missing <- setdiff(by, names(sessions))
  if (length(missing) > 0L) {
    stop(sprintf("The sessions table has no column '%s'.", missing[1]), call. = FALSE)
  }
  # The groups go by the place of each value among its column's values, not
  # by the values written one after the other: "a.b" with "c" is not "a"
  # with "b.c".
  group <- interaction(lapply(sessions[by], function(column) {
    column <- as.character(column)
    column[is.na(column)] <- ""
    as.integer(factor(column))
  }), drop = TRUE, lex.order = TRUE)
  rows <- lapply(split(seq_len(nrow(sessions)), group), function(here) {
    cbind(
      sessions[here[1], by, drop = FALSE],
      split_half(sessions$d_odd[here], sessions$d_even[here], conf_level)
    )
  })
  result <- do.call(rbind, rows)
  rownames(result) <- NULL
  result
}

#' Agreement of two measurements of the same people
#'
#' The intraclass correlation of two measurements, each of the same people:
#' a test and its retest, or the same test answered in two ways. Two are
#' given, both for a single measurement in a two-way model (McGraw & Wong,
#' 1996):
#'
#' - **agreement**, ICC(A,1): the two measurements should give the same
#'   number. A shift between them, such as everyone being faster the second
#'   time, lowers it.
#' - **consistency**, ICC(C,1): the two measurements should put people in
#'   the same order with the same distances. A shift that is the same for
#'   everyone does not lower it.
#'
#' Reporting both shows whether a low agreement comes from a shift or from
#' people changing places.
#'
#' @param first,second The two measurements, one pair for each person. A
#'   pair with a missing value is left out.
#' @inheritParams split_half
#'
#' @return A data frame with two rows, `type` `"agreement"` and
#'   `"consistency"`: the coefficient `icc`, the limits of its confidence
#'   interval `lower` and `upper`, and the number of people `n`. The figures
#'   are `NA` with fewer than three people.
#' @references
#' McGraw, K. O., & Wong, S. P. (1996). Forming inferences about some
#' intraclass correlation coefficients. *Psychological Methods, 1*(1),
#' 30-46. \doi{10.1037/1082-989X.1.1.30}
#' @examples
#' session_1 <- c(0.42, 0.15, 0.73, -0.10, 0.55, 0.31, 0.88, 0.02)
#' session_2 <- c(0.50, 0.05, 0.61,  0.08, 0.49, 0.44, 0.79, -0.06)
#' icc(session_1, session_2)
#' @export
icc <- function(first, second, conf_level = 0.95) {
  pairs <- complete_pairs(first, second)
  check_level(conf_level)
  icc_matrix(cbind(pairs$first, pairs$second), conf_level)
}

# The two coefficients for a table of n people (rows) by k measurements
# (columns), from the mean squares of a two-way analysis of variance. The
# formulas and the intervals are those of McGraw & Wong (1996), for a
# single measurement in the two-way models.
icc_matrix <- function(values, conf_level = 0.95) {
  n <- nrow(values)
  k <- ncol(values)
  result <- data.frame(
    type = c("agreement", "consistency"),
    icc = NA_real_, lower = NA_real_, upper = NA_real_, n = n,
    stringsAsFactors = FALSE
  )
  if (n < 3L || k < 2L) {
    return(result)
  }
  grand <- mean(values)
  ss_rows <- k * sum((rowMeans(values) - grand)^2)
  ss_columns <- n * sum((colMeans(values) - grand)^2)
  ss_total <- sum((values - grand)^2)
  ss_error <- ss_total - ss_rows - ss_columns
  if (ss_error < 1e-12 * ss_total) {
    # What is left is the rounding of the sums, not disagreement.
    ss_error <- 0
  }
  msr <- ss_rows / (n - 1)
  msc <- ss_columns / (k - 1)
  mse <- ss_error / ((n - 1) * (k - 1))
  if (msr == 0 && mse == 0) {
    return(result)
  }
  tail <- 1 - (1 - conf_level) / 2
  df_error <- (n - 1) * (k - 1)

  consistency <- (msr - mse) / (msr + (k - 1) * mse)
  agreement <- (msr - mse) / (msr + (k - 1) * mse + k / n * (msc - mse))
  result$icc <- c(agreement, consistency)
  if (mse == 0) {
    # No disagreement beyond a shift: the ratio of the mean squares has no
    # distribution to take an interval from.
    return(result)
  }

  f <- msr / mse
  f_low <- f / stats::qf(tail, n - 1, df_error)
  f_high <- f * stats::qf(tail, df_error, n - 1)
  result$lower[2] <- (f_low - 1) / (f_low + k - 1)
  result$upper[2] <- (f_high - 1) / (f_high + k - 1)

  if (agreement < 1) {
    a <- k * agreement / (n * (1 - agreement))
    b <- 1 + k * agreement * (n - 1) / (n * (1 - agreement))
    v <- (a * msc + b * mse)^2 /
      ((a * msc)^2 / (k - 1) + (b * mse)^2 / df_error)
    f_low <- stats::qf(tail, n - 1, v)
    f_high <- stats::qf(tail, v, n - 1)
    shared <- k * msc + (k * n - k - n) * mse
    result$lower[1] <- n * (msr - f_low * mse) / (f_low * shared + n * msr)
    result$upper[1] <- n * (f_high * msr - mse) / (shared + n * f_high * msr)
  }
  result
}

#' Limits of agreement
#'
#' How far two measurements of the same person lie apart, in the units of
#' the score (Bland & Altman, 1986): the mean of the differences, which is
#' the `bias` of the second measurement against the first, and the two
#' limits between which 95% of the differences are expected to lie, the
#' bias plus and minus 1.96 times the standard deviation of the differences.
#'
#' A correlation says whether two measurements put people in the same
#' order. The limits say what a researcher needs to know before using one in
#' place of the other: by how much a single person's two scores can differ.
#' Whether that is little enough is a judgement about the test, not a
#' result of the calculation.
#'
#' The limits assume that the differences are spread about normally and do
#' not grow with the size of the score. Plot the differences against the
#' means of the pairs to see whether that holds.
#'
#' @param first,second The two measurements, one pair for each person. A
#'   pair with a missing value is left out. The differences are `second`
#'   minus `first`.
#' @param conf_level The level of the confidence intervals of the bias and
#'   of each limit. The limits themselves are always those for 95% of the
#'   differences.
#'
#' @return A data frame with one row: `n`; `bias` with `bias_lower` and
#'   `bias_upper`; the standard deviation of the differences `sd`;
#'   `lower_limit` and `upper_limit`, each with the two ends of its
#'   confidence interval (`lower_limit_lower`, `lower_limit_upper`,
#'   `upper_limit_lower`, `upper_limit_upper`). The intervals of the limits
#'   are the approximate ones of Bland & Altman (1999).
#' @references
#' Bland, J. M., & Altman, D. G. (1986). Statistical methods for assessing
#' agreement between two methods of clinical measurement. *The Lancet,
#' 327*(8476), 307-310. \doi{10.1016/S0140-6736(86)90837-8}
#'
#' Bland, J. M., & Altman, D. G. (1999). Measuring agreement in method
#' comparison studies. *Statistical Methods in Medical Research, 8*(2),
#' 135-160. \doi{10.1177/096228029900800204}
#' @examples
#' keyboard <- c(0.42, 0.15, 0.73, -0.10, 0.55, 0.31, 0.88, 0.02)
#' touch    <- c(0.50, 0.05, 0.61,  0.08, 0.49, 0.44, 0.79, -0.06)
#' limits_of_agreement(keyboard, touch)
#' @export
limits_of_agreement <- function(first, second, conf_level = 0.95) {
  pairs <- complete_pairs(first, second)
  check_level(conf_level)
  n <- nrow(pairs)
  result <- data.frame(
    n = n, bias = NA_real_, bias_lower = NA_real_, bias_upper = NA_real_,
    sd = NA_real_,
    lower_limit = NA_real_, lower_limit_lower = NA_real_, lower_limit_upper = NA_real_,
    upper_limit = NA_real_, upper_limit_lower = NA_real_, upper_limit_upper = NA_real_
  )
  if (n < 2L) {
    return(result)
  }
  difference <- pairs$second - pairs$first
  bias <- mean(difference)
  s <- stats::sd(difference)
  t <- stats::qt(1 - (1 - conf_level) / 2, n - 1)
  se_bias <- s / sqrt(n)
  se_limit <- s * sqrt(1 / n + 1.96^2 / (2 * (n - 1)))
  result$bias <- bias
  result$bias_lower <- bias - t * se_bias
  result$bias_upper <- bias + t * se_bias
  result$sd <- s
  result$lower_limit <- bias - 1.96 * s
  result$lower_limit_lower <- result$lower_limit - t * se_limit
  result$lower_limit_upper <- result$lower_limit + t * se_limit
  result$upper_limit <- bias + 1.96 * s
  result$upper_limit_lower <- result$upper_limit - t * se_limit
  result$upper_limit_upper <- result$upper_limit + t * se_limit
  result
}

#' Test whether two measurements are equivalent
#'
#' Two one-sided tests for paired measurements (Schuirmann, 1987): is the
#' mean difference between two measurements of the same people both above
#' the lower end of a margin and below its upper end? Finding no difference
#' with an ordinary test does not show that two measurements are the same;
#' this test can.
#'
#' The margin is the largest difference that would not matter, and it has to
#' be chosen and written down before the data are seen, best in a
#' preregistration. It has no default here for that reason.
#'
#' @param first,second The two measurements, one pair for each person. A
#'   pair with a missing value is left out. The differences are `second`
#'   minus `first`.
#' @param margin The margin, in the units of the score: one positive number
#'   for a margin of that much either way, or two numbers, the lowest and
#'   the highest difference that still count as equivalent.
#' @param alpha The level of each of the two tests.
#'
#' @return A data frame with one row: `n`; the mean `difference` with the
#'   limits `lower` and `upper` of its confidence interval of level
#'   1 - 2 * alpha (90% for an alpha of 0.05); the margin as `margin_low`
#'   and `margin_high`; the two statistics `t_low` and `t_high` with their
#'   degrees of freedom `df`; `p`, the larger of the two p-values; and
#'   `equivalent`, whether `p` is below `alpha`, which is the same as the
#'   interval lying inside the margin. When every pair has the same
#'   difference there is no spread to test with: the difference is given as
#'   it is, with both limits equal to it, `p` is 0 when it lies inside the
#'   margin and 1 when it does not, and the two statistics are `NA`.
#' @references
#' Schuirmann, D. J. (1987). A comparison of the two one-sided tests
#' procedure and the power approach for assessing the equivalence of average
#' bioavailability. *Journal of Pharmacokinetics and Biopharmaceutics,
#' 15*(6), 657-680. \doi{10.1007/BF01068419}
#'
#' Lakens, D. (2017). Equivalence tests: A practical primer for t tests,
#' correlations, and meta-analyses. *Social Psychological and Personality
#' Science, 8*(4), 355-362. \doi{10.1177/1948550617697177}
#' @examples
#' keyboard <- c(0.42, 0.15, 0.73, -0.10, 0.55, 0.31, 0.88, 0.02)
#' touch    <- c(0.50, 0.05, 0.61,  0.08, 0.49, 0.44, 0.79, -0.06)
#' equivalence_test(keyboard, touch, margin = 0.15)
#' @export
equivalence_test <- function(first, second, margin, alpha = 0.05) {
  pairs <- complete_pairs(first, second)
  if (missing(margin) || !is.numeric(margin) || anyNA(margin) || !length(margin) %in% 1:2) {
    stop("Give the margin: the largest difference that would not matter, fixed before the data were seen.", call. = FALSE)
  }
  if (length(margin) == 1L) {
    if (margin <= 0) {
      stop("A margin given as one number is above zero.", call. = FALSE)
    }
    margin <- c(-margin, margin)
  }
  if (margin[1] >= margin[2]) {
    stop("A margin given as two numbers has the lower one first.", call. = FALSE)
  }
  if (!is.numeric(alpha) || length(alpha) != 1L || is.na(alpha) || alpha <= 0 || alpha >= 0.5) {
    stop("'alpha' is one number between 0 and 0.5.", call. = FALSE)
  }
  n <- nrow(pairs)
  result <- data.frame(
    n = n, difference = NA_real_, lower = NA_real_, upper = NA_real_,
    margin_low = margin[1], margin_high = margin[2],
    t_low = NA_real_, t_high = NA_real_, df = NA_real_, p = NA_real_,
    equivalent = NA
  )
  if (n < 2L) {
    return(result)
  }
  difference <- pairs$second - pairs$first
  se <- stats::sd(difference) / sqrt(n)
  df <- n - 1
  mean_difference <- mean(difference)
  if (se == 0) {
    # Every pair has the same difference: there is no spread to test with,
    # and the difference is known as it is.
    inside <- mean_difference > margin[1] && mean_difference < margin[2]
    result$difference <- result$lower <- result$upper <- mean_difference
    result$df <- df
    result$p <- if (inside) 0 else 1
    result$equivalent <- inside
    return(result)
  }
  t_low <- (mean_difference - margin[1]) / se
  t_high <- (mean_difference - margin[2]) / se
  p <- max(
    stats::pt(t_low, df, lower.tail = FALSE),
    stats::pt(t_high, df, lower.tail = TRUE)
  )
  result$difference <- mean_difference
  result$lower <- mean_difference - stats::qt(1 - alpha, df) * se
  result$upper <- mean_difference + stats::qt(1 - alpha, df) * se
  result$t_low <- t_low
  result$t_high <- t_high
  result$df <- df
  result$p <- p
  result$equivalent <- p < alpha
  result
}

# ---------------------------------------------------------------------------

# Two measurements as pairs, without those that lack a value.
complete_pairs <- function(first, second) {
  if (!is.numeric(first) || !is.numeric(second)) {
    stop("The two measurements are numbers.", call. = FALSE)
  }
  if (length(first) != length(second)) {
    stop(sprintf(
      "The two measurements go in pairs, and there are %d of one and %d of the other.",
      length(first), length(second)
    ), call. = FALSE)
  }
  keep <- is.finite(first) & is.finite(second)
  data.frame(first = as.numeric(first[keep]), second = as.numeric(second[keep]))
}

check_level <- function(conf_level) {
  if (!is.numeric(conf_level) || length(conf_level) != 1L || is.na(conf_level) ||
        conf_level <= 0 || conf_level >= 1) {
    stop("'conf_level' is one number between 0 and 1, such as 0.95.", call. = FALSE)
  }
}
