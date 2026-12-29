# Reading an export: the three shared examples, as zips and as folders, and
# exports that were damaged on purpose.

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
example <- function(name) {
  file <- system.file("extdata", name, package = "opentests")
  stopifnot(nzchar(file))
  file
}
iat_zip <- example("iat-export-20270119-0905.zip")
tmt_zip <- example("tmt-export-20270119-0905.zip")
decision_zip <- example("decision-tasks-export-20270119-0905.zip")

# A table of the shared repository, every value as text.
shared <- function(name) {
  utils::read.csv(file.path("shared", name), colClasses = "character",
                  na.strings = character(0), check.names = FALSE, encoding = "UTF-8")
}
# An export opened into a new folder, as a computer does with a zip.
opened <- function(zip) {
  folder <- tempfile("export-")
  dir.create(folder)
  utils::unzip(zip, exdir = folder)
  folder
}
# The first file of an opened export, changed by a function and written back.
rewrite_first_file <- function(folder, change) {
  file <- list.files(folder, pattern = "-export-.*\\.json$", full.names = TRUE)
  info <- jsonlite::fromJSON(file, simplifyVector = FALSE)
  writeLines(jsonlite::toJSON(change(info), auto_unbox = TRUE, digits = NA), file)
}
# The first file made true again after a table was changed on purpose.
refresh_first_file <- function(folder) {
  rewrite_first_file(folder, function(info) {
    for (i in seq_along(info$files)) {
      here <- file.path(folder, info$files[[i]]$name)
      info$files[[i]]$bytes <- file.size(here)
      info$files[[i]]$sha256 <- opentests:::sha256_file(here)
    }
    info
  })
}

# --- The Implicit Association Test ---------------------------------------

iat <- read_export(iat_zip)
stopifnot(inherits(iat, "opentests_export"), iat$kind == "iat")
stopifnot(nrow(iat$sessions) == 2, nrow(iat$trials) == 360, !is.null(iat$codebook))
stopifnot(nrow(iat$exports) == 1, iat$exports$sessions == 2, iat$exports$saved_sessions == 5)
stopifnot(iat$exports$app == "Example app", iat$exports$app_version == "1.0", iat$exports$selection)
stopifnot(format(iat$exports$exported_at, "%Y-%m-%d %H:%M:%S", tz = "UTC") == "2027-01-19 08:05:30")

sessions <- iat$sessions
# A code with a comma and quotes comes through whole; no code is NA.
stopifnot(identical(sessions$participant, c("P-02, \"pilot\"", NA)))
# Versions stay text, flags are TRUE and FALSE, instants are in UTC.
stopifnot(is.character(sessions$app_version), identical(sessions$app_version, c("2.0", "2.0")))
stopifnot(is.character(sessions$test_version), is.character(sessions$system_version))
stopifnot(is.logical(sessions$valid), identical(sessions$valid, c(TRUE, FALSE)))
stopifnot(inherits(sessions$started_at, "POSIXct"), attr(sessions$started_at, "tzone") == "UTC")
stopifnot(format(sessions$started_at[1], "%Y-%m-%dT%H:%M:%OS3") == "2027-01-15T09:30:12.480")
stopifnot(is.integer(sessions$errors), identical(sessions$errors, c(16L, 40L)))
stopifnot(is.double(sessions$d_score), isTRUE(all.equal(sessions$d_score[1], -0.246111)))
# A session that is not valid has no score.
stopifnot(is.na(sessions$d_score[2]), is.na(sessions$d_odd[2]))
# Sessions oldest first, and the trials in the order of their sessions.
stopifnot(!is.unsorted(sessions$started_at))
stopifnot(identical(unique(iat$trials$session_id), sessions$session_id))
stopifnot(is.logical(iat$trials$block_scored), is.integer(iat$trials$trial), is.double(iat$trials$latency_ms))

# Every value is the one in the shared table of all five sessions.
all_sessions <- shared("iat-sessions.csv")
rows <- match(sessions$session_id, all_sessions$session_id)
stopifnot(!anyNA(rows))
stopifnot(isTRUE(all.equal(sessions$mean_latency_ms, as.numeric(all_sessions$mean_latency_ms[rows]))))
stopifnot(identical(sessions$device_model, all_sessions$device_model[rows]))

printed <- utils::capture.output(print(iat))
stopifnot(any(grepl("2 sessions, of the 5 saved on the device: a selection", printed, fixed = TRUE)))
stopifnot(any(grepl("trials (360 rows), and a codebook", printed, fixed = TRUE)))

# --- Trail making ---------------------------------------------------------

tmt <- read_export(tmt_zip)
stopifnot(tmt$kind == "trail-making", nrow(tmt$sessions) == 2, nrow(tmt$targets) == 63, is.null(tmt$codebook))
# A seed can be larger than R's integers and must not be lost.
stopifnot(is.double(tmt$sessions$seed), identical(tmt$sessions$seed, c(4000000000, 31)))
# Letters of another alphabet come through.
stopifnot(identical(tmt$sessions$participant, c(NA, "\u03a0-01")))
stopifnot(is.logical(tmt$sessions$part_1_completed), is.integer(tmt$sessions$part_2_reached))
stopifnot(is.na(tmt$sessions$part_2_total_ms[1]), tmt$sessions$part_2_total_ms[2] == 29900)
stopifnot(is.character(tmt$targets$label), is.character(tmt$targets$part), is.double(tmt$targets$x))
stopifnot(is.logical(tmt$targets$practice), is.integer(tmt$targets$position))

# --- Decision Tasks -------------------------------------------------------

decision <- read_export(decision_zip)
stopifnot(decision$kind == "decision-tasks", nrow(decision$sessions) == 3)
stopifnot(nrow(decision$scores) == 12, nrow(decision$choices) == 170)
stopifnot(is.double(decision$scores$k), is.logical(decision$scores$rises), is.character(decision$scores$score))
stopifnot(is.character(decision$choices$answer), is.double(decision$choices$sooner), is.integer(decision$choices$number))
stopifnot(is.logical(decision$sessions$completed), identical(decision$sessions$completed, c(TRUE, TRUE, FALSE)))
# A seed is the same kind of number whether it is small or large.
stopifnot(is.double(decision$sessions$seed), identical(decision$sessions$seed, c(41, 54, 55)))

# --- Every column the apps write has a type decided -----------------------
# A new column in the shared repository fails here until its type is chosen.

for (name in list.files("shared", pattern = "-(sessions|trials|targets|scores|choices)\\.csv$")) {
  columns <- names(shared(name))
  types <- opentests:::column_types(columns)
  if (anyNA(types)) {
    stop(sprintf("%s: no type for %s", name, paste(columns[is.na(types)], collapse = ", ")))
  }
}
# And the types written here are those of the IAT's own codebook.
codebook <- shared("iat-codebook.csv")
stopifnot(identical(opentests:::column_types(codebook$column), codebook$type))
# A column nobody knows stays text, with nothing guessed.
stopifnot(is.na(opentests:::column_types("a_new_column")))
stopifnot(identical(opentests:::convert_column(c("007", NA), NA), c("007", NA)))
stopifnot(is.null(opentests:::convert_column(c("1", "yes"), "flag")))
stopifnot(is.null(opentests:::convert_column(c("1.5", "fast"), "number")))
stopifnot(is.null(opentests:::convert_column("yesterday", "timestamp")))
stopifnot(identical(opentests:::convert_column(c("3", NA), "integer"), c(3L, NA)))
stopifnot(identical(opentests:::convert_column("4294967295", "integer"), 4294967295))

# --- An opened export reads as its zip does -------------------------------

for (zip in c(iat_zip, tmt_zip, decision_zip)) {
  folder <- opened(zip)
  from_zip <- read_export(zip)
  from_folder <- read_export(folder)
  from_folder$exports$file <- from_zip$exports$file
  stopifnot(identical(from_zip, from_folder))
  # What a computer leaves beside the files does not matter.
  writeLines("x", file.path(folder, ".DS_Store"))
  writeLines("notes", file.path(folder, "my notes.txt"))
  stopifnot(nrow(read_export(folder)$sessions) == nrow(from_zip$sessions))
}

with_saved <- read_export(tmt_zip, json = TRUE)
stopifnot(length(with_saved$saved) == 2)
stopifnot(identical(
  vapply(with_saved$saved, function(session) session$id, character(1)),
  with_saved$sessions$session_id
))
stopifnot(is.null(tmt$saved))

# --- A word that looks like a missing value stays a word -------------------

folder <- opened(iat_zip)
table <- list.files(folder, pattern = "iat-sessions-.*\\.csv$", full.names = TRUE)
lines <- readLines(table, encoding = "UTF-8")
lines[3] <- sub("^([^,]*),,", "\\1,NA,", lines[3])
writeLines(lines, table, useBytes = TRUE)
refresh_first_file(folder)
stopifnot(identical(read_export(folder)$sessions$participant[2], "NA"))

# --- A column of a newer app takes its type from the codebook --------------

folder <- opened(iat_zip)
table <- list.files(folder, pattern = "iat-sessions-.*\\.csv$", full.names = TRUE)
writeLines(paste0(readLines(table, encoding = "UTF-8"), c(",touches,notes", ",7,007", ",8,")), table, useBytes = TRUE)
book <- list.files(folder, pattern = "iat-codebook-.*\\.csv$", full.names = TRUE)
writeLines(c(readLines(book, encoding = "UTF-8"), "sessions,touches,integer,How often the screen was touched."),
           book, useBytes = TRUE)
refresh_first_file(folder)
newer <- read_export(folder)
stopifnot(identical(newer$sessions$touches, c(7L, 8L)))
# One the codebook does not name either stays text.
stopifnot(identical(newer$sessions$notes, c("007", NA)))

# A column that is not what its type says is left as text, with a warning.
folder <- opened(iat_zip)
table <- list.files(folder, pattern = "iat-sessions-.*\\.csv$", full.names = TRUE)
lines <- readLines(table, encoding = "UTF-8")
lines[2] <- sub(",Android,16,90,", ",Android,16,fast,", lines[2], fixed = TRUE)
writeLines(lines, table, useBytes = TRUE)
refresh_first_file(folder)
warned <- tryCatch(read_export(folder), warning = function(w) conditionMessage(w))
stopifnot(is.character(warned), grepl("the column 'display_hz' should be of type 'number'", warned, fixed = TRUE))
stopifnot(identical(suppressWarnings(read_export(folder))$sessions$display_hz, c("fast", NA)))

# --- Exports that are not what the app wrote -------------------------------

# One character of a table changed, with the size kept.
folder <- opened(iat_zip)
table <- list.files(folder, pattern = "iat-sessions-.*\\.csv$", full.names = TRUE)
bytes <- readBin(table, "raw", file.size(table))
place <- which(bytes == charToRaw("7"))[5]
bytes[place] <- charToRaw("8")
writeBin(bytes, table)
fails(read_export(folder), "is not the file the app wrote")

# A table cut short.
folder <- opened(tmt_zip)
table <- list.files(folder, pattern = "tmt-targets-.*\\.csv$", full.names = TRUE)
writeBin(readBin(table, "raw", 2000), table)
fails(read_export(folder), "cut short")

# A file missing.
folder <- opened(decision_zip)
invisible(file.remove(list.files(folder, pattern = "scores", full.names = TRUE)))
fails(read_export(folder), "which is not there")

# A later version of the format, another kind of file, a wrong count.
folder <- opened(iat_zip)
rewrite_first_file(folder, function(info) {
  info$formatVersion <- 2
  info
})
fails(read_export(folder), "Install a newer version of the package")
rewrite_first_file(folder, function(info) {
  info$formatVersion <- 1
  info$format <- "something/else"
  info
})
fails(read_export(folder), "does not name a kind of export")
rewrite_first_file(folder, function(info) {
  info$format <- "open-tests/iat-export"
  info$sessions <- 3
  info
})
fails(read_export(folder), "holds 3 sessions, and its sessions table has 2")
rewrite_first_file(folder, function(info) {
  info$sessions <- 2
  info$files[[1]]$name <- "../outside.csv"
  info
})
fails(read_export(folder), "does not list its files")
writeLines("{ not json", list.files(folder, pattern = "iat-export-.*\\.json$", full.names = TRUE))
fails(read_export(folder), "cannot be read")

# A zip that was cut short on the way, a file that is no zip, nothing at all.
cut <- tempfile(fileext = ".zip")
writeBin(readBin(iat_zip, "raw", 9000), cut)
fails(read_export(cut), "cannot be opened as a zip file")
no_zip <- tempfile(fileext = ".zip")
writeLines("hello", no_zip)
fails(read_export(no_zip), "cannot be opened as a zip file")
fails(read_export(tempfile()), "There is no file or folder")
empty <- tempfile("empty-")
dir.create(empty)
fails(read_export(empty), "is not an export of an Open Tests app")

# --- Several exports as one ------------------------------------------------

# The same export twice: every session once.
twice <- read_exports(c(iat_zip, iat_zip))
stopifnot(nrow(twice$exports) == 2, nrow(twice$sessions) == 2, nrow(twice$trials) == 360)
stopifnot(identical(twice$sessions, iat$sessions), identical(twice$trials, iat$trials))
stopifnot(any(grepl("2 sessions were in more than one file, kept once",
                    utils::capture.output(print(twice)), fixed = TRUE)))

# A folder that holds a zip and an opened export.
folder <- opened(iat_zip)
invisible(file.copy(iat_zip, folder))
together <- read_exports(folder)
stopifnot(nrow(together$exports) == 2, nrow(together$sessions) == 2)

# A folder of a study: a zip, and exports opened in folders inside it, as a
# double click leaves them, one of them two folders down. All are read.
study <- tempfile("study-")
dir.create(file.path(study, "tablet 2", "monday"), recursive = TRUE)
invisible(file.copy(iat_zip, study))
invisible(file.copy(list.files(opened(iat_zip), full.names = TRUE), file.path(study, "tablet 2")))
later <- opened(iat_zip)
for (table in list.files(later, pattern = "iat-(sessions|trials)-.*\\.csv$", full.names = TRUE)) {
  writeLines(gsub("5B0C1E2A-000", "5B0C1E2A-200", readLines(table, encoding = "UTF-8"), fixed = TRUE),
             table, useBytes = TRUE)
}
refresh_first_file(later)
invisible(file.copy(list.files(later, full.names = TRUE), file.path(study, "tablet 2", "monday")))
whole <- read_exports(study)
stopifnot(nrow(whole$exports) == 3, nrow(whole$sessions) == 4, nrow(whole$trials) == 720)
stopifnot(setequal(whole$exports$file, c("iat-export-20270119-0905.zip", "tablet 2", "monday")))
# The same when the folder is one of several paths.
stopifnot(nrow(read_exports(c(study, iat_zip))$exports) == 4)
# A folder with nothing of an app in it, however deep, is said to be so.
dir.create(file.path(empty <- tempfile("empty-"), "inside"), recursive = TRUE)
fails(read_exports(empty), "No export of an Open Tests app was found")
fails(read_export(tempdir()), "is not an export of an Open Tests app")

# Two exports with different sessions: the second one made here from the
# first, with new ids, later days and one column more, as a newer app writes.
folder <- opened(iat_zip)
for (table in list.files(folder, pattern = "iat-(sessions|trials)-.*\\.csv$", full.names = TRUE)) {
  lines <- readLines(table, encoding = "UTF-8")
  lines <- gsub("5B0C1E2A-000", "5B0C1E2A-100", lines, fixed = TRUE)
  lines <- gsub("2027-01-1", "2027-01-0", lines, fixed = TRUE)
  if (grepl("iat-sessions", table)) {
    lines <- paste0(lines, c(",new_column", ",7", ",8"))
  }
  writeLines(lines, table, useBytes = TRUE)
}
refresh_first_file(folder)
both <- read_exports(c(iat_zip, folder))
stopifnot(nrow(both$sessions) == 4, nrow(both$trials) == 720)
stopifnot(!is.unsorted(both$sessions$started_at))
# The sessions of the second export are older and come first.
stopifnot(identical(substr(both$sessions$session_id, 10, 13), c("1002", "1003", "0002", "0003")))
stopifnot(identical(unique(both$trials$session_id), both$sessions$session_id))
# The column only one export has is empty in the rows of the other.
stopifnot(identical(both$sessions$new_column, c("7", "8", NA, NA)))
stopifnot(inherits(both$sessions$started_at, "POSIXct"), is.logical(both$sessions$valid))

# Two exports that disagree about a session.
folder <- opened(iat_zip)
table <- list.files(folder, pattern = "iat-sessions-.*\\.csv$", full.names = TRUE)
lines <- readLines(table, encoding = "UTF-8")
lines[2] <- sub("Pixel 9", "Pixel 8", lines[2], fixed = TRUE)
writeLines(lines, table, useBytes = TRUE)
refresh_first_file(folder)
fails(read_exports(c(iat_zip, folder)), "do not say the same about it")

# Two exports that agree about a session and not about one of its trials.
folder <- opened(iat_zip)
table <- list.files(folder, pattern = "iat-trials-.*\\.csv$", full.names = TRUE)
lines <- readLines(table, encoding = "UTF-8")
stopifnot(grepl(",1,", lines[2], fixed = TRUE))
lines[2] <- sub(",1,", ",2,", lines[2], fixed = TRUE)
writeLines(lines, table, useBytes = TRUE)
refresh_first_file(folder)
fails(read_exports(c(iat_zip, folder)), "do not say the same about it in the trials table")

# A trials table with rows of a session the sessions table does not have.
folder <- opened(iat_zip)
table <- list.files(folder, pattern = "iat-sessions-.*\\.csv$", full.names = TRUE)
lines <- readLines(table, encoding = "UTF-8")
stopifnot(grepl("5B0C1E2A-000", lines[3], fixed = TRUE))
lines[3] <- sub("5B0C1E2A-000", "5B0C1E2A-900", lines[3], fixed = TRUE)
writeLines(lines, table, useBytes = TRUE)
refresh_first_file(folder)
fails(read_exports(folder), "which its sessions table does not have")
fails(read_export(folder), "which its sessions table does not have")

# Exports of two different tests.
fails(read_exports(c(iat_zip, tmt_zip)), "are of different tests")

# --- A zip that a person made again from the opened folder -----------------
# Its files lie inside a folder, and a Mac adds files of its own.

if (nzchar(Sys.which("zip"))) {
  work <- tempfile("again-")
  dir.create(file.path(work, "my export"), recursive = TRUE)
  utils::unzip(tmt_zip, exdir = file.path(work, "my export"))
  writeLines("x", file.path(work, "my export", ".DS_Store"))
  again <- file.path(work, "again.zip")
  old <- setwd(work)
  utils::zip(again, "my export", flags = "-rq")
  setwd(old)
  made_again <- read_export(again)
  made_again$exports$file <- tmt$exports$file
  stopifnot(identical(made_again, tmt))
}

cat("test-read: all passed\n")
