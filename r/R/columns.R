# What each kind of export is, by the format its first file names: the prefix
# of its file names and the tables it holds.
export_kinds <- function() {
  list(
    "open-tests/iat-export" = list(
      kind = "iat", prefix = "iat",
      tables = c("sessions", "trials")
    ),
    "open-tests/trail-export" = list(
      kind = "trail-making", prefix = "tmt",
      tables = c("sessions", "targets")
    ),
    "open-tests/decision-export" = list(
      kind = "decision-tasks", prefix = "decision-tasks",
      tables = c("sessions", "scores", "choices")
    )
  )
}

# The version of the export format this package reads.
export_format_version <- 1

# The type of every column the apps write, by its name. A name means the same
# in every table that has it. The types are those of the IAT's codebook:
#   text       left as it is (a code such as "007" or a version such as "2.0"
#              must not become a number)
#   timestamp  an instant in UTC
#   flag       1 or 0
#   integer    a whole number
#   number     a number with decimals, or a whole number that can be larger
#              than R's integers (a seed)
known_columns <- function() {
  of_type <- function(type, names) stats::setNames(rep(type, length(names)), names)
  c(
    of_type("text", c(
      "session_id", "participant", "test_id", "test_version", "language",
      "time_point", "response_input", "left_target", "left_attribute",
      "score_error", "device_model", "system", "system_version",
      "app_version", "app_build", "test_file_sha256",
      "block_left", "block_right", "stimulus", "category", "role",
      "correct_side",
      "input", "tools", "hand_used", "writing_hand", "part_1", "part_2",
      "density_basis", "part", "generator", "label",
      "rewards", "procedure", "score", "limit", "reason", "group",
      "delay_unit", "sooner_side", "answer"
    )),
    of_type("timestamp", c("started_at", "finished_at")),
    of_type("flag", c(
      "reference_pairing_first", "valid", "block_scored",
      "seed_fixed", "marks_reached", "sound_on_mistake", "sound_on_reached",
      "vibration_on_mistake", "result_shown", "practice",
      "completed", "rises", "flat"
    )),
    of_type("integer", c(
      "band", "scored_trials", "fast_trials", "slow_trials", "errors",
      "measurement_version",
      "block", "trial",
      "countdown_s", "sheet", "near_trail", "position", "mistakes_before",
      "choices", "answered", "interruptions", "number", "item", "delay_place"
    )),
    of_type("number", c(
      "duration_s", "d_score", "raw_d", "display_hz", "window_width",
      "window_height", "text_scale", "error_rate", "mean_latency_ms",
      "d_odd", "d_even", "onset_ms", "first_latency_ms", "latency_ms",
      "seed", "difference_ms", "ratio", "reach_margin",
      "sheet_width_pt", "sheet_height_pt", "circle_diameter_pt",
      "sheet_width_mm", "sheet_height_mm", "circle_diameter_mm",
      "trail_length", "x", "y", "distance", "reached_ms", "segment_ms",
      "sooner", "sooner_shown", "later", "delay_count", "delay_days",
      "response_ms", "interrupted_ms", "indifference_point",
      "k", "ln_k", "ed50_days", "consistency", "later_share", "area"
    ))
  )
}

# Columns that come in a numbered series: one for each pair of blocks of an
# IAT, one set for each of the first two parts of a trail making session.
numbered_columns <- function() {
  c(
    "^d_pair_[0-9]+$" = "number",
    "^part_[0-9]+_(completed|timed_out)$" = "flag",
    "^part_[0-9]+_(reached|targets|mistakes|near_trail)$" = "integer",
    "^part_[0-9]+_(time_limit_s|total_ms|interrupted_ms|trail_length)$" = "number"
  )
}

# The type of each of the columns named, or NA for a column this package does
# not know. A codebook, when the export has one, comes first: it travels with
# the data and names the columns of a newer app.
column_types <- function(columns, codebook = NULL) {
  types <- rep(NA_character_, length(columns))
  if (!is.null(codebook)) {
    types <- codebook$type[match(columns, codebook$column)]
  }
  unknown <- is.na(types)
  types[unknown] <- unname(known_columns()[columns[unknown]])
  series <- numbered_columns()
  for (pattern in names(series)) {
    match <- is.na(types) & grepl(pattern, columns)
    types[match] <- series[[pattern]]
  }
  types
}

# A table as it was read, every column text, with each column turned into
# its type. Nothing is guessed: a column of an unknown type stays text, and
# so does one whose values are not what its type says, with a warning.
convert_table <- function(table, codebook, label) {
  types <- column_types(names(table), codebook)
  for (i in seq_along(table)) {
    text <- table[[i]]
    text[!nzchar(text)] <- NA_character_
    converted <- convert_column(text, types[i])
    if (is.null(converted)) {
      warning(sprintf(
        "In %s the column '%s' should be of type '%s' and is not: it is left as text.",
        label, names(table)[i], types[i]
      ), call. = FALSE)
      converted <- text
    }
    table[[i]] <- converted
  }
  table
}

# One column as its type, or NULL when a value does not fit the type.
convert_column <- function(text, type) {
  there <- !is.na(text)
  if (is.na(type) || !type %in% c("flag", "timestamp", "integer", "number")) {
    return(text)
  }
  if (type == "flag") {
    if (!all(text[there] %in% c("0", "1"))) {
      return(NULL)
    }
    return(text == "1")
  }
  if (type == "timestamp") {
    instant <- as.POSIXct(text, format = "%Y-%m-%dT%H:%M:%OSZ", tz = "UTC")
    if (anyNA(instant[there])) {
      return(NULL)
    }
    return(instant)
  }
  number <- suppressWarnings(as.numeric(text))
  if (anyNA(number[there])) {
    return(NULL)
  }
  if (type == "integer") {
    whole <- number[there]
    if (all(whole == round(whole)) && all(abs(whole) <= .Machine$integer.max)) {
      return(as.integer(number))
    }
  }
  number
}
