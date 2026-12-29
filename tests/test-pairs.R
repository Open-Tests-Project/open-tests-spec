# Pairing the two sessions of each participant, and counting what belongs
# together.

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
said <- function(expression) {
  text <- NULL
  withCallingHandlers(expression, message = function(m) {
    text <<- conditionMessage(m)
    invokeRestart("muffleMessage")
  })
  text
}

sessions <- data.frame(
  participant = c("P01", "P02", "P03", "P01", "P02", NA, "P04", "007"),
  time_point = c("before", "before", "before", "after", "after", "after", "after", "before"),
  d_score = c(0.42, 0.15, 0.73, 0.50, NA, 0.61, 0.08, 0.3),
  started_at = as.POSIXct("2027-01-15", tz = "UTC") + 3600 * 1:8,
  stringsAsFactors = FALSE
)

# Two values, named: "before" is the first measurement.
pairs <- suppressMessages(pair_sessions(sessions, by = "time_point", levels = c("before", "after")))
stopifnot(identical(names(pairs), c("participant", "first", "second")))
stopifnot(identical(pairs$participant, "P01"), pairs$first == 0.42, pairs$second == 0.50)
stopifnot(identical(attr(pairs, "levels"), c("before", "after")))
# What was left out is said: P02 has no score after, P03 and 007 no session
# after, P04 none before; one session has no code.
message <- said(pair_sessions(sessions, by = "time_point", levels = c("before", "after")))
stopifnot(grepl("1 participant has a score in both 'before' and 'after'", message, fixed = TRUE))
stopifnot(grepl("4 with a score in only one of the two", message, fixed = TRUE))
stopifnot(grepl("1 session without a participant code", message, fixed = TRUE))

# Without the two values named, they are taken in the order of the alphabet.
pairs <- suppressMessages(pair_sessions(sessions, by = "time_point"))
stopifnot(identical(attr(pairs, "levels"), c("after", "before")), pairs$first == 0.50, pairs$second == 0.42)

# A code that looks like a number stays what it is.
more <- rbind(sessions, data.frame(
  participant = "007", time_point = "after", d_score = 0.2,
  started_at = as.POSIXct("2027-01-16", tz = "UTC")
))
pairs <- suppressMessages(pair_sessions(more, by = "time_point", levels = c("before", "after")))
stopifnot(identical(pairs$participant, c("P01", "007")))

# A participant with two sessions in one of the two: the researcher chooses.
again <- rbind(more, data.frame(
  participant = "P01", time_point = "after", d_score = 0.9,
  started_at = as.POSIXct("2027-01-17", tz = "UTC")
))
fails(pair_sessions(again, by = "time_point", levels = c("before", "after")),
      "1 participant has more than one session with time_point = 'after' (P01)")
oldest <- suppressMessages(pair_sessions(again, by = "time_point", levels = c("before", "after"), duplicates = "first"))
newest <- suppressMessages(pair_sessions(again, by = "time_point", levels = c("before", "after"), duplicates = "last"))
stopifnot(oldest$second[oldest$participant == "P01"] == 0.50)
stopifnot(newest$second[newest$participant == "P01"] == 0.90)
# Oldest and newest go by when a session started, not by its row.
shuffled <- again[nrow(again):1, ]
oldest <- suppressMessages(pair_sessions(shuffled, by = "time_point", levels = c("before", "after"), duplicates = "first"))
stopifnot(oldest$second[oldest$participant == "P01"] == 0.50)

# Another score and another column to tell the two apart.
tmt <- data.frame(
  participant = c("A", "A", "B", "B"),
  input = c("draw", "tap", "draw", "tap"),
  part_2_total_ms = c(60000, 52000, 81000, 70500)
)
pairs <- suppressMessages(pair_sessions(tmt, by = "input", score = "part_2_total_ms"))
stopifnot(identical(pairs$first, c(60000, 81000)), identical(pairs$second, c(52000, 70500)))

third <- rbind(sessions, data.frame(
  participant = "P09", time_point = "later", d_score = 0.1,
  started_at = as.POSIXct("2027-01-18", tz = "UTC")
))
fails(pair_sessions(third, by = "time_point"), "has 3 different values (after, before, later)")
fails(pair_sessions(sessions, by = "visit"), "no column 'visit'")
fails(pair_sessions(sessions, by = "time_point", score = "participant"), "does not hold numbers")
fails(pair_sessions(sessions, by = "time_point", levels = c("before", "before")), "two different values")
fails(pair_sessions(list(), by = "time_point"), "is the sessions table")

# The pairs go straight into the statistics.
study <- data.frame(
  participant = rep(sprintf("P%02d", 1:12), 2),
  response_input = rep(c("keyboard", "touch"), each = 12),
  d_score = c(
    0.42, 0.15, 0.73, -0.10, 0.55, 0.31, 0.88, 0.02, 0.47, 0.64, 0.25, 0.39,
    0.50, 0.05, 0.61, 0.08, 0.49, 0.44, 0.79, -0.06, 0.58, 0.52, 0.33, 0.30
  )
)
pairs <- suppressMessages(pair_sessions(study, by = "response_input"))
stopifnot(nrow(pairs) == 12, equivalence_test(pairs$first, pairs$second, margin = 0.1)$equivalent)
stopifnot(abs(icc(pairs$first, pairs$second)$icc[1] - 0.9208559467) < 1e-9)

# --- Counting the sessions that belong together ---------------------------

file <- system.file("extdata", "tmt-export-20270119-0905.zip", package = "opentests")
counted <- count_sessions(read_export(file))
stopifnot(identical(names(counted), c("test_id", "test_version", "input", "system", "app_version", "n")))
stopifnot(nrow(counted) == 2, all(counted$n == 1L))
stopifnot(identical(counted$test_id, c("trail-making-short", "trail-making-short-el")))

file <- system.file("extdata", "iat-export-20270119-0905.zip", package = "opentests")
iat <- read_export(file)
counted <- count_sessions(iat)
stopifnot(nrow(counted) == 1, counted$n == 2L, counted$response_input == "touch", counted$time_point == "")
by_valid <- count_sessions(iat, by = "valid")
stopifnot(identical(by_valid$valid, c("FALSE", "TRUE")), identical(by_valid$n, c(1L, 1L)))
fails(count_sessions(iat, by = "visit"), "no column 'visit'")
fails(count_sessions(iat$sessions), "is what read_export()")

cat("test-pairs: all passed\n")
