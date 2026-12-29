# The simulated study gives what its model says, has the shape of a real
# export, and the kit's scripts run on it.

library(opentests)

fails <- function(expression, with) {
  message <- tryCatch({
    expression
    NA_character_
  }, error = function(e) conditionMessage(e))
  if (is.na(message) || !grepl(with, message, fixed = TRUE)) {
    stop(sprintf("expected an error with '%s' and got: %s", with, message))
  }
}
pairs_of <- function(sessions, by, levels) {
  suppressMessages(pair_sessions(sessions, by = by, levels = levels))
}

# --- The shape of a real export --------------------------------------------

sessions <- simulate_iat_study(n = 50, seed = 7)
real <- read_export(system.file("extdata", "iat-export-20270119-0905.zip", package = "opentests"))$sessions
stopifnot(all(names(sessions) %in% names(real)))
stopifnot(identical(lapply(sessions, class), lapply(real[names(sessions)], class)))
stopifnot(all(sessions$test_id == "simulated-iat"))
stopifnot(!anyDuplicated(sessions$session_id), !is.unsorted(sessions$started_at))
stopifnot(identical(sort(unique(sessions$response_input)), c("keyboard", "touch")))
stopifnot(identical(sort(unique(sessions$time_point)), c("1", "2")))
stopifnot(length(unique(sessions$participant)) <= 50, all(grepl("^S[0-9]{2}$", sessions$participant)))
# A session that is not valid has no score, as in an export.
stopifnot(all(is.na(sessions$d_score[!sessions$valid])), !anyNA(sessions$d_score[sessions$valid]))
stopifnot(all(is.na(sessions$d_odd[!sessions$valid])))
# The score is the mean of its two halves.
ok <- sessions$valid
stopifnot(isTRUE(all.equal(sessions$d_score[ok], (sessions$d_odd[ok] + sessions$d_even[ok]) / 2)))

# --- The same seed, the same study; R's own numbers left alone -------------

stopifnot(identical(simulate_iat_study(n = 50, seed = 7), sessions))
stopifnot(!identical(simulate_iat_study(n = 50, seed = 8), sessions))
set.seed(123)
expected <- stats::runif(3)
set.seed(123)
invisible(simulate_iat_study(n = 10, seed = 99))
stopifnot(identical(stats::runif(3), expected))
# Without a seed, two studies differ.
stopifnot(!identical(simulate_iat_study(n = 20), simulate_iat_study(n = 20)))

# --- Everyone and everything, when nothing is lost -------------------------

full <- simulate_iat_study(n = 31, invalid = 0, missing = 0, seed = 1)
stopifnot(nrow(full) == 31 * 4, all(full$valid), all(table(full$participant) == 4))
# Half the participants take the keyboard first, half the touch screen.
first_taken <- vapply(split(full[full$time_point == "1", ], full$participant[full$time_point == "1"]),
                      function(own) own$response_input[which.min(own$started_at)], character(1))
stopifnot(sum(first_taken == "keyboard") %in% 15:16, sum(first_taken == "touch") %in% 15:16)
# The retest is a week later.
by_time <- tapply(as.numeric(full$started_at), full$time_point, min)
stopifnot(by_time[["2"]] - by_time[["1"]] == 7 * 86400)

one <- simulate_iat_study(n = 12, conditions = "touch", time_points = c("before", "after", "later"),
                          invalid = 0, missing = 0, seed = 1)
stopifnot(nrow(one) == 36, all(one$response_input == "touch"))
stopifnot(identical(unique(one$time_point), c("before", "after", "later")))

# --- What the model says, in a study large enough to see it -----------------
# With the defaults: reliability 0.8038, retest 0.5322, standard deviation
# 0.3838.

large <- simulate_iat_study(n = 20000, invalid = 0, missing = 0, seed = 2026)
near <- function(value, expected, tolerance) abs(value - expected) < tolerance
stopifnot(near(stats::sd(large$d_score), sqrt(0.28^2 + 0.20^2 + 0.17^2), 0.005))
stopifnot(near(mean(large$d_score), 0.35, 0.01))

touch <- large[large$response_input == "touch", ]
stopifnot(near(iat_split_half(touch[touch$time_point == "1", ])$reliability, 0.8038, 0.01))
retest <- pairs_of(touch, "time_point", c("1", "2"))
stopifnot(near(icc(retest$first, retest$second)$icc[1], 0.5322, 0.015))
# Two conditions on the same day share the day and agree as two halves do.
same_day <- pairs_of(large[large$time_point == "1", ], "response_input", c("keyboard", "touch"))
stopifnot(near(icc(same_day$first, same_day$second)$icc[1], 0.8038, 0.01))

# The two shifts, each the second minus the first.
shifted <- simulate_iat_study(n = 20000, condition_shift = 0.10, retest_shift = -0.05,
                              invalid = 0, missing = 0, seed = 2027)
conditions <- pairs_of(shifted[shifted$time_point == "1", ], "response_input", c("keyboard", "touch"))
stopifnot(near(limits_of_agreement(conditions$first, conditions$second)$bias, 0.10, 0.01))
times <- pairs_of(shifted[shifted$response_input == "keyboard", ], "time_point", c("1", "2"))
stopifnot(near(limits_of_agreement(times$first, times$second)$bias, -0.05, 0.01))

# Sessions lost and sessions not valid, in the shares asked for.
lossy <- simulate_iat_study(n = 20000, invalid = 0.10, missing = 0.20, seed = 3)
stopifnot(near(nrow(lossy) / 80000, 0.80, 0.01), near(mean(!lossy$valid), 0.10, 0.01))

# No variation between people: every score is the mean and its shifts.
flat <- simulate_iat_study(n = 5, sd_person = 0, sd_occasion = 0, sd_error = 0, mean = 0.2,
                           condition_shift = 0.1, invalid = 0, missing = 0, seed = 1)
stopifnot(isTRUE(all.equal(sort(unique(round(flat$d_score, 10))), c(0.2, 0.3))))

fails(simulate_iat_study(n = "ten"), "'n' is one number")
fails(simulate_iat_study(n = 2.5), "whole number")
fails(simulate_iat_study(n = 10, conditions = c("a", "b", "c")), "1 to 2 different labels")
fails(simulate_iat_study(n = 10, conditions = c("a", "a")), "different labels")
fails(simulate_iat_study(n = 10, sd_error = -1), "'sd_error' is one number")
fails(simulate_iat_study(n = 10, missing = 1.5), "'missing' is one number")

# --- The kit ----------------------------------------------------------------

folder <- file.path(tempfile("study-"), "my study")
written <- suppressMessages(study_kit(folder))
stopifnot(identical(sort(basename(written)), c("analysis.R", "data-protection.md", "preregistration.md", "sample-size.R")))
stopifnot(all(file.exists(written)))
# A file that is there is never written over.
writeLines("mine", file.path(folder, "analysis.R"))
fails(study_kit(folder), "already has")
stopifnot(identical(readLines(file.path(folder, "analysis.R")), "mine"))
fails(study_kit(NA_character_), "is the path of the folder")

# The analysis runs as it is, and says that its figures are not data.
kit <- system.file("kit", package = "opentests")
output <- utils::capture.output(suppressMessages(source(file.path(kit, "analysis.R"), local = new.env())))
stopifnot(any(grepl("THESE ARE NOT DATA", output, fixed = TRUE)))
for (part in c("Equivalence of 'touch' and 'keyboard'", "Split-half reliability", "Test and retest")) {
  stopifnot(any(grepl(part, output, fixed = TRUE)))
}

# The script for the sample size runs too, here with a few small studies.
script <- readLines(file.path(kit, "sample-size.R"))
script <- sub("^sizes <- .*", "sizes <- c(30, 60)", script)
script <- sub("^studies <- .*", "studies <- 20", script)
stopifnot(sum(grepl("^sizes <- c\\(30, 60\\)$", script)) == 1, sum(grepl("^studies <- 20$", script)) == 1)
output <- utils::capture.output(eval(parse(text = script), envir = new.env()))
rows <- grep("^ +(30|60) ", output, value = TRUE)
stopifnot(length(rows) == 2)

# What the preregistration names is what the package has.
text <- paste(readLines(file.path(kit, "preregistration.md"), encoding = "UTF-8"), collapse = "\n")
named <- unique(regmatches(text, gregexpr("`[a-z_]+\\(\\)`", text))[[1]])
named <- gsub("[`()]", "", named)
stopifnot(length(named) >= 4, all(named %in% getNamespaceExports("opentests")))

cat("test-simulate: all passed\n")
