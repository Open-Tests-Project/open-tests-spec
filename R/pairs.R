#' Put two sessions of each participant side by side
#'
#' A validation study compares two measurements of the same people: the first
#' session and the retest, the touch screen and the keyboard, drawing and
#' tapping. This takes the sessions table and gives one row for each
#' participant, with the score of each of the two.
#'
#' Sessions without a participant code cannot be paired and are left out.
#' So is a participant who has a score in only one of the two. A message
#' says how many of each there were, so that the numbers can go into the
#' report.
#'
#' An app raises its measurement version (the column `measurement_version`)
#' when it changes what it measures: the timing, what is shown, the
#' procedure. A participant whose two sessions ran on the same system with
#' two different numbers was not measured twice in the same way, and a
#' warning names how many there are. They are kept: whether they count is
#' the researcher's decision.
#'
#' @param sessions The sessions table of an export.
#' @param by The column that tells the two measurements apart, such as
#'   `"time_point"` or `"response_input"`.
#' @param score The column that holds the score to compare.
#' @param levels The two values of `by` to compare, the first measurement
#'   and the second. May be left out when the column has exactly two.
#' @param id The column that says who a session belongs to.
#' @param duplicates What to do when a participant has more than one session
#'   in one of the two: `"stop"` (the default) names them and stops, so that
#'   the choice is made by the researcher and not by the software; `"first"`
#'   and `"last"` take the oldest or the newest session.
#'
#' @return A data frame with one row for each participant who has both
#'   scores: the participant code, `first` and `second`. Its attribute
#'   `"levels"` holds the two values compared.
#' @examples
#' sessions <- data.frame(
#'   participant = c("P01", "P01", "P02", "P02", "P03"),
#'   time_point  = c("1", "2", "1", "2", "1"),
#'   d_score     = c(0.42, 0.50, 0.15, 0.05, 0.73)
#' )
#' pair_sessions(sessions, by = "time_point")
#' @export
pair_sessions <- function(sessions, by, score = "d_score", levels = NULL,
                          id = "participant",
                          duplicates = c("stop", "first", "last")) {
  duplicates <- match.arg(duplicates)
  if (!is.data.frame(sessions)) {
    stop("'sessions' is the sessions table of an export, such as export$sessions.", call. = FALSE)
  }
  for (column in c(by, score, id)) {
    if (!is.character(column) || length(column) != 1L || !column %in% names(sessions)) {
      stop(sprintf("The sessions table has no column '%s'.", paste(column, collapse = ", ")), call. = FALSE)
    }
  }
  if (!is.numeric(sessions[[score]])) {
    stop(sprintf("The column '%s' does not hold numbers.", score), call. = FALSE)
  }

  who <- as.character(sessions[[id]])
  which_one <- as.character(sessions[[by]])
  no_code <- is.na(who) | !nzchar(who)
  if (is.null(levels)) {
    levels <- sort(unique(which_one[!no_code & !is.na(which_one)]))
    if (length(levels) != 2L) {
      stop(sprintf(
        "The column '%s' has %d different values (%s). Name the two to compare with levels = c(first, second).",
        by, length(levels), paste(utils::head(levels, 6), collapse = ", ")
      ), call. = FALSE)
    }
  }
  levels <- as.character(levels)
  if (length(levels) != 2L || anyNA(levels) || levels[1] == levels[2]) {
    stop("'levels' names two different values: the first measurement and the second.", call. = FALSE)
  }

  if ("started_at" %in% names(sessions)) {
    oldest_first <- order(sessions$started_at)
  } else {
    oldest_first <- seq_len(nrow(sessions))
  }
  one_side <- function(level) {
    rows <- oldest_first[!no_code[oldest_first] & which_one[oldest_first] %in% level]
    several <- unique(who[rows][duplicated(who[rows])])
    if (length(several) > 0L) {
      if (duplicates == "stop") {
        stop(sprintf(
          "%d participant%s more than one session with %s = '%s' (%s). Remove the sessions that do not count, or choose with duplicates = \"first\" or \"last\".",
          length(several), if (length(several) == 1L) " has" else "s have", by, level,
          paste(utils::head(several, 5), collapse = ", ")
        ), call. = FALSE)
      }
      rows <- if (duplicates == "first") {
        rows[!duplicated(who[rows])]
      } else {
        rows[!duplicated(who[rows], fromLast = TRUE)]
      }
    }
    rows
  }
  first_rows <- one_side(levels[1])
  second_rows <- one_side(levels[2])
  first <- stats::setNames(sessions[[score]][first_rows], who[first_rows])
  second <- stats::setNames(sessions[[score]][second_rows], who[second_rows])

  everyone <- union(names(first), names(second))
  pairs <- data.frame(
    id = everyone,
    first = unname(first[everyone]),
    second = unname(second[everyone]),
    stringsAsFactors = FALSE
  )
  names(pairs)[1] <- id
  complete <- !is.na(pairs$first) & !is.na(pairs$second)
  message(sprintf(
    "%d participant%s a score in both '%s' and '%s'. Left out: %d with a score in only one of the two, and %d session%s without a participant code.",
    sum(complete), if (sum(complete) == 1L) " has" else "s have", levels[1], levels[2],
    sum(!complete), sum(no_code), if (sum(no_code) == 1L) "" else "s"
  ))
  measured_apart <- measured_differently(
    sessions,
    first_rows[match(pairs[[id]][complete], who[first_rows])],
    second_rows[match(pairs[[id]][complete], who[second_rows])]
  )
  if (sum(measured_apart) > 0L) {
    warning(sprintf(
      "%d participant%s the two sessions with different measurement versions of the app (%s): the app changed what it measures in between. count_sessions() shows which versions there are.",
      sum(measured_apart), if (sum(measured_apart) == 1L) " has" else "s have",
      paste(utils::head(pairs[[id]][complete][measured_apart], 5), collapse = ", ")
    ), call. = FALSE)
  }
  pairs <- pairs[complete, , drop = FALSE]
  rownames(pairs) <- NULL
  attr(pairs, "levels") <- levels
  pairs
}

# Whether the two sessions of each pair, given by their rows, were measured
# with different measurement versions. The number is one app's on one system,
# so it is compared only where both sessions name the same system; a session
# from before the apps wrote the number does not say, and is not counted.
measured_differently <- function(sessions, first_rows, second_rows) {
  if (!"measurement_version" %in% names(sessions)) {
    return(rep(FALSE, length(first_rows)))
  }
  version <- sessions$measurement_version
  one <- version[first_rows]
  other <- version[second_rows]
  apart <- !is.na(one) & !is.na(other) & one != other
  if ("system" %in% names(sessions)) {
    system <- as.character(sessions$system)
    apart <- apart & !is.na(system[first_rows]) & !is.na(system[second_rows]) &
      system[first_rows] == system[second_rows]
  }
  apart
}

#' Count the sessions that belong together
#'
#' Scores from two versions of a test, from two ways of answering or from an
#' app that changed in between are not the same measurement and should not
#' be pooled without a reason. This counts the sessions of an export by what
#' tells such groups apart, so that a mixed set shows before it is analysed.
#'
#' @param export What [read_export()] or [read_exports()] gave.
#' @param by The columns to count by. Left out, they are the test and its
#'   version, the way of answering, the time point, the system, the app's
#'   version and its measurement version, as far as the kind of export has
#'   them. The measurement version is the number an app raises when it
#'   changes what it measures: sessions of one system with one number were
#'   measured in the same way, whatever the app's version.
#'
#' @return A data frame with one row for each group and its number of
#'   sessions, `n`.
#' @examples
#' file <- system.file("extdata", "tmt-export-20270119-0905.zip",
#'                     package = "opentests")
#' count_sessions(read_export(file))
#' @export
count_sessions <- function(export, by = NULL) {
  if (!inherits(export, "opentests_export")) {
    stop("'export' is what read_export() or read_exports() gave.", call. = FALSE)
  }
  sessions <- export$sessions
  if (is.null(by)) {
    by <- intersect(
      c("test_id", "test_version", "response_input", "input", "time_point",
        "system", "app_version", "measurement_version"),
      names(sessions)
    )
  }
  missing <- setdiff(by, names(sessions))
  if (length(missing) > 0L) {
    stop(sprintf("The sessions table has no column '%s'.", missing[1]), call. = FALSE)
  }
  groups <- sessions[by]
  groups[] <- lapply(groups, function(column) {
    column <- as.character(column)
    column[is.na(column)] <- ""
    column
  })
  counted <- stats::aggregate(
    list(n = rep(1L, nrow(groups))), by = groups, FUN = sum
  )
  counted <- counted[do.call(order, unname(counted[by])), , drop = FALSE]
  rownames(counted) <- NULL
  counted
}
