# The analysis of the validation study described in preregistration.md:
# the same people take one Implicit Association Test with a keyboard and on
# the touch screen, at two time points.
#
# It runs as it is, on a simulated study. To run it on the real study, set
# `simulated` to FALSE and put every zip the apps exported in the folder
# "exports". Nothing else has to change, if part 2 below says what the
# preregistration says.
#
#     Rscript analysis.R

library(opentests)

# --- 1. The sessions ------------------------------------------------------

simulated <- TRUE

if (simulated) {
  sessions <- simulate_iat_study(n = 100, seed = 20300107)
  cat("THESE ARE NOT DATA: a simulated study, to try the analysis.\n\n")
} else {
  study <- read_exports("exports")
  print(study)
  cat("\n")
  sessions <- study$sessions
}

# --- 2. What the preregistration fixed -------------------------------------
# Copy these from the preregistration. They are not to be changed once the
# data have been seen.

test <- "simulated-iat"          # the id of the test, as the export names it
reference <- "keyboard"          # the established way of answering
compared <- "touch"              # the way of answering that is validated
first_time <- "1"                # the label of the first time point
second_time <- "2"               # the label of the retest
margin <- 0.15                   # the largest difference in D that would not matter
alpha <- 0.05

# --- 3. Which sessions count ----------------------------------------------

cat("Sessions, by what tells them apart\n")
groups <- c("test_id", "test_version", "response_input", "time_point")
counted <- stats::aggregate(
  list(sessions = rep(1L, nrow(sessions)), valid = sessions$valid %in% TRUE),
  by = lapply(sessions[groups], function(column) ifelse(is.na(column), "", as.character(column))),
  FUN = sum
)
print(counted, row.names = FALSE)
cat("\n")

# One test only. A session that is not valid has no score, by the rule of
# the test file, and drops out of every comparison by itself.
sessions <- sessions[sessions$test_id == test, ]
if (length(unique(sessions$test_version)) > 1) {
  stop("The sessions are of more than one version of the test. Decide which count before going on.")
}
at_first <- sessions[sessions$time_point %in% first_time, ]
at_second <- sessions[sessions$time_point %in% second_time, ]

# --- 4. Is the touch screen equivalent to the keyboard? --------------------
# The confirmatory test: the two ways of answering at the first time point.

cat(sprintf("Equivalence of '%s' and '%s' at time point %s, margin %s\n",
            compared, reference, first_time, margin))
conditions <- pair_sessions(at_first, by = "response_input", levels = c(reference, compared))
print(equivalence_test(conditions$first, conditions$second, margin = margin, alpha = alpha),
      row.names = FALSE)
cat("\n")

# --- 5. How far apart can one person's two scores lie? ---------------------

cat("Agreement of the two ways of answering at the first time point\n")
print(icc(conditions$first, conditions$second), row.names = FALSE)
print(limits_of_agreement(conditions$first, conditions$second), row.names = FALSE)
cat("\n")

# --- 6. Reliability --------------------------------------------------------

cat("Split-half reliability (odd and even trials, Spearman-Brown)\n")
print(iat_split_half(sessions, by = c("response_input", "time_point")), row.names = FALSE)
cat("\n")

cat("Test and retest, for each way of answering\n")
for (condition in c(reference, compared)) {
  one <- sessions[sessions$response_input %in% condition, ]
  cat(sprintf("  %s\n", condition))
  retest <- pair_sessions(one, by = "time_point", levels = c(first_time, second_time))
  print(icc(retest$first, retest$second), row.names = FALSE)
}
cat("\n")

# --- 7. What ran -----------------------------------------------------------
# For the report: the versions that produced these figures.

cat(sprintf("%s, opentests %s\n", R.version.string, utils::packageVersion("opentests")))
if (!simulated) {
  print(study$exports, row.names = FALSE)
  ran <- c("app_version", "app_build", "measurement_version", "system", "test_version", "test_file_sha256")
  print(unique(sessions[intersect(ran, names(sessions))]), row.names = FALSE)
}
