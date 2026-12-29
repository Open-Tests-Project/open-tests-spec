#' Simulate the sessions of an IAT validation study
#'
#' Makes up the sessions table of a study in which each participant takes an
#' Implicit Association Test in one or two conditions (such as the keyboard
#' and the touch screen) at one or more time points. The table has the
#' columns of a real export that an analysis uses, so the script written on
#' it runs unchanged on the real sessions later. It is for trying an analysis
#' and for choosing a sample size before any data exist, and for nothing
#' else: **these are not data.** Every session has the test id
#' `"simulated-iat"`.
#'
#' Scores are made up, not trials. A session's two half scores are
#'
#' \deqn{mean + person + day + shifts + noise,}
#'
#' where `person` is what stays the same for a participant (standard
#' deviation `sd_person`), `day` is what a participant brings to one time
#' point and shares between the conditions taken then (`sd_occasion`), and
#' `noise` is the error of measurement, drawn anew for each half
#' (`sd_error` for a whole test, so a half has `sd_error` times the square
#' root of 2). The score, `d_score`, is the mean of the two halves.
#'
#' What the model implies, with `total` the sum of the three variances:
#'
#' - split-half reliability, and the agreement of two conditions taken at
#'   the same time point: `(sd_person^2 + sd_occasion^2) / total`;
#' - the agreement of a test and its retest: `sd_person^2 / total`.
#'
#' The defaults give 0.80 and 0.53 with a standard deviation of the scores
#' of 0.38. They are round figures of the size reported for the IAT, chosen
#' to have something to start from; replace them with figures from the
#' literature on the test and the population of the study.
#'
#' @param n The number of participants.
#' @param conditions One or two values of `response_input`. With two, half
#'   the participants take the first one first and half the second.
#' @param time_points The labels of the time points, in order.
#' @param mean The mean score in the first condition at the first time
#'   point.
#' @param sd_person,sd_occasion,sd_error The three standard deviations
#'   described above.
#' @param condition_shift How much higher the scores of the second
#'   condition are than those of the first.
#' @param retest_shift How much higher the scores of each time point are
#'   than those of the one before.
#' @param invalid The share of sessions the app would not score (too many
#'   fast answers). They are in the table with `valid` `FALSE` and no score.
#' @param missing The share of sessions that never took place. They are not
#'   in the table.
#' @param seed A number to get the same table again. The state of R's
#'   random numbers outside the function is left as it was.
#'
#' @return A data frame with one row for each session, oldest first, and
#'   the columns `session_id`, `participant`, `test_id`, `test_version`,
#'   `started_at`, `valid`, `d_score`, `time_point`, `response_input`,
#'   `d_odd` and `d_even`, each of the type [read_export()] gives.
#' @references
#' Greenwald, A. G., Brendl, M., Cai, H., Cvencek, D., Dovidio, J. F.,
#' Friese, M., ... Wiers, R. W. (2022). Best research practices for using
#' the Implicit Association Test. *Behavior Research Methods, 54*(3),
#' 1161-1180. \doi{10.3758/s13428-021-01624-3} (average internal
#' consistency .80 and average test-retest correlation .50, the figures the
#' defaults are near.)
#' @examples
#' sessions <- simulate_iat_study(n = 60, seed = 1)
#' head(sessions)
#'
#' # Touch against keyboard at the first time point.
#' first <- sessions[sessions$time_point == "1", ]
#' pairs <- pair_sessions(first, by = "response_input",
#'                        levels = c("keyboard", "touch"))
#' equivalence_test(pairs$first, pairs$second, margin = 0.15)
#' @export
simulate_iat_study <- function(n,
                               conditions = c("keyboard", "touch"),
                               time_points = c("1", "2"),
                               mean = 0.35,
                               sd_person = 0.28,
                               sd_occasion = 0.20,
                               sd_error = 0.17,
                               condition_shift = 0,
                               retest_shift = 0,
                               invalid = 0.03,
                               missing = 0.05,
                               seed = NULL) {
  one_number <- function(value, name, low, high) {
    if (!is.numeric(value) || length(value) != 1L || is.na(value) || value < low || value > high) {
      stop(sprintf("'%s' is one number from %s to %s.", name, low, high), call. = FALSE)
    }
  }
  one_number(n, "n", 1, 1e6)
  if (n != round(n)) {
    stop("'n' is a whole number of participants.", call. = FALSE)
  }
  labels <- function(value, name, most) {
    if (!is.character(value) || !length(value) %in% seq_len(most) || anyNA(value) || anyDuplicated(value)) {
      stop(sprintf("'%s' holds 1 to %d different labels.", name, most), call. = FALSE)
    }
  }
  labels(conditions, "conditions", 2L)
  labels(time_points, "time_points", 20L)
  one_number(mean, "mean", -Inf, Inf)
  one_number(sd_person, "sd_person", 0, Inf)
  one_number(sd_occasion, "sd_occasion", 0, Inf)
  one_number(sd_error, "sd_error", 0, Inf)
  one_number(condition_shift, "condition_shift", -Inf, Inf)
  one_number(retest_shift, "retest_shift", -Inf, Inf)
  one_number(invalid, "invalid", 0, 1)
  one_number(missing, "missing", 0, 1)

  if (!is.null(seed)) {
    one_number(seed, "seed", -.Machine$integer.max, .Machine$integer.max)
    global <- globalenv()
    before <- if (exists(".Random.seed", envir = global, inherits = FALSE)) {
      get(".Random.seed", envir = global, inherits = FALSE)
    }
    on.exit(if (is.null(before)) {
      rm(".Random.seed", envir = global)
    } else {
      assign(".Random.seed", before, envir = global)
    }, add = TRUE)
    set.seed(seed)
  }

  conditions_n <- length(conditions)
  times_n <- length(time_points)
  cells <- expand.grid(
    condition = seq_len(conditions_n), time = seq_len(times_n), person = seq_len(n)
  )
  person <- stats::rnorm(n, 0, sd_person)
  day <- matrix(stats::rnorm(n * times_n, 0, sd_occasion), nrow = n)
  expected <- mean + person[cells$person] + day[cbind(cells$person, cells$time)] +
    condition_shift * (cells$condition - 1) + retest_shift * (cells$time - 1)
  d_odd <- expected + stats::rnorm(nrow(cells), 0, sd_error * sqrt(2))
  d_even <- expected + stats::rnorm(nrow(cells), 0, sd_error * sqrt(2))

  # A time point a week after the one before, a participant an hour after
  # the one before, and the second condition ten minutes after the first.
  # Every other participant takes the second condition first.
  second <- ifelse(cells$person %% 2 == 0, cells$condition == 1, cells$condition == 2)
  started <- as.POSIXct("2030-01-07 09:00:00", tz = "UTC") +
    7 * 86400 * (cells$time - 1) + 3600 * (cells$person - 1) +
    600 * (second & conditions_n == 2L)

  not_valid <- stats::runif(nrow(cells)) < invalid
  never <- stats::runif(nrow(cells)) < missing
  d_odd[not_valid] <- NA_real_
  d_even[not_valid] <- NA_real_
  sessions <- data.frame(
    session_id = sprintf("SIMULATED-%06d-%02d-%d", cells$person, cells$time, cells$condition),
    participant = sprintf("S%0*d", nchar(n), cells$person),
    test_id = "simulated-iat",
    test_version = "0",
    started_at = started,
    valid = !not_valid,
    d_score = (d_odd + d_even) / 2,
    time_point = time_points[cells$time],
    response_input = conditions[cells$condition],
    d_odd = d_odd,
    d_even = d_even,
    stringsAsFactors = FALSE
  )
  sessions <- sessions[!never, , drop = FALSE]
  sessions <- sessions[order(sessions$started_at, sessions$session_id), , drop = FALSE]
  rownames(sessions) <- NULL
  sessions
}

#' Start a validation study from the kit
#'
#' Copies the kit into a folder: a preregistration to fill in, the script of
#' the analysis it describes, a script that helps to choose the number of
#' participants, and a sheet for an ethics board on what the apps do with
#' the data. The two scripts run as they are, on a simulated study, and the
#' analysis runs on the real exports once one line is changed.
#'
#' The kit is written for one study: the same people take an Implicit
#' Association Test on the touch screen and with a keyboard, twice, a week
#' or more apart. It is a starting point to change, not a rule.
#'
#' @param folder Where to put the files. It is made when it is not there.
#'   A file that is already there is never written over.
#'
#' @return The paths of the files, invisibly.
#' @examples
#' folder <- file.path(tempdir(), "my-study")
#' study_kit(folder)
#' list.files(folder)
#' @export
study_kit <- function(folder) {
  if (!is.character(folder) || length(folder) != 1L || is.na(folder) || !nzchar(folder)) {
    stop("'folder' is the path of the folder for the study.", call. = FALSE)
  }
  kit <- system.file("kit", package = "opentests")
  files <- list.files(kit)
  there <- files[file.exists(file.path(folder, files))]
  if (length(there) > 0L) {
    stop(sprintf(
      "'%s' already has %s. Nothing was written: a file of yours is never written over.",
      folder, paste(there, collapse = ", ")
    ), call. = FALSE)
  }
  dir.create(folder, recursive = TRUE, showWarnings = FALSE)
  if (!all(file.copy(file.path(kit, files), folder))) {
    stop(sprintf("The files could not be written to '%s'.", folder), call. = FALSE)
  }
  message(sprintf(
    "Written to '%s': %s. Start with preregistration.md.",
    folder, paste(files, collapse = ", ")
  ))
  invisible(file.path(folder, files))
}
