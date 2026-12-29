#' Read an export of an Open Tests app
#'
#' Reads what a researcher takes off a device with the app's export: one zip,
#' or the folder a computer made of it when it opened the zip by itself.
#' Before any table is read, every file is held against the export's first
#' file, which names each file with its size and its SHA-256. A file that is
#' missing, cut short or changed stops the reading with a message that names
#' it.
#'
#' Each column gets its type from the codebook in the export, when it has
#' one, and from the description of the format otherwise. Nothing is guessed
#' from the values: a participant code such as `007` stays text, and so does
#' a version such as `2.0`. What was empty in the file is `NA`.
#'
#' @param path A zip exported by an app, or a folder that holds the files of
#'   one export.
#' @param json Whether to read the saved sessions as well, which hold
#'   everything the app recorded (for trail making, the line that was drawn).
#'   They are large, and the tables are enough for most analyses.
#'
#' @return A list of class `opentests_export` with:
#'   \describe{
#'     \item{`kind`}{`"iat"`, `"trail-making"` or `"decision-tasks"`.}
#'     \item{`sessions`}{One row for each session, oldest first.}
#'     \item{`trials`, `targets`, `scores`, `choices`}{The other tables of
#'       that kind of export.}
#'     \item{`codebook`}{What every column is, when the export has one.}
#'     \item{`exports`}{One row for each export file that was read: the app
#'       and its version, when it was made, how many sessions it holds and
#'       how many were saved on the device at that moment.}
#'     \item{`saved`}{With `json = TRUE`, the saved sessions as a list.}
#'   }
#'
#' @seealso [read_exports()] for the exports of several devices or days.
#' @examples
#' file <- system.file("extdata", "iat-export-20270119-0905.zip",
#'                     package = "opentests")
#' export <- read_export(file)
#' export
#' export$sessions[, c("participant", "test_id", "d_score")]
#' @export
read_export <- function(path, json = FALSE) {
  found <- locate_exports(path)
  if (length(found) == 0L) {
    stop(sprintf(
      "'%s' is not an export of an Open Tests app: it has no first file with a name such as iat-export-20270119-0905.json.",
      path
    ), call. = FALSE)
  }
  if (length(found) > 1L) {
    stop(sprintf(
      "'%s' holds %d exports. Read them together with read_exports().",
      path, length(found)
    ), call. = FALSE)
  }
  combine_exports(list(read_one(found[[1]], json = json)))
}

#' Read several exports as one
#'
#' The sessions of a study often come as several zips: one from each device,
#' or one for each day. This reads them all and puts their tables together.
#' A session that is in more than one export is kept once; if two exports
#' disagree about it, the reading stops and names the session.
#'
#' All the exports have to be of the same kind of test.
#'
#' @param paths Zips and folders as for [read_export()], or folders that
#'   hold any number of zips and of opened exports. A folder is searched
#'   through: an export in a folder inside it, as a zip opened by a double
#'   click leaves it, is read as well.
#' @inheritParams read_export
#'
#' @return As [read_export()], with one row in `exports` for each file read.
#' @examples
#' file <- system.file("extdata", "iat-export-20270119-0905.zip",
#'                     package = "opentests")
#' both <- read_exports(c(file, file))
#' nrow(both$sessions)
#' @export
read_exports <- function(paths, json = FALSE) {
  if (!is.character(paths) || length(paths) == 0L) {
    stop("Give the paths of the exports to read.", call. = FALSE)
  }
  found <- list()
  for (path in paths) {
    here <- if (length(path) == 1L && !is.na(path) && dir.exists(path)) exports_within(path) else locate_exports(path)
    if (length(here) == 0L) {
      stop(sprintf(
        if (length(paths) == 1L && dir.exists(path)) "No export of an Open Tests app was found in '%s'."
        else "'%s' is not an export of an Open Tests app.",
        path
      ), call. = FALSE)
    }
    found <- c(found, here)
  }
  combine_exports(lapply(found, read_one, json = json))
}

#' @export
print.opentests_export <- function(x, ...) {
  files <- nrow(x$exports)
  cat(sprintf("Open Tests export: %s\n", x$kind))
  apps <- unique(sprintf("%s %s (%s)", x$exports$app, x$exports$app_version, x$exports$app_build))
  cat(sprintf(
    "  %d export file%s, made by %s\n",
    files, if (files == 1L) "" else "s", paste(apps, collapse = ", ")
  ))
  cat(sprintf("  %d session%s", nrow(x$sessions), if (nrow(x$sessions) == 1L) "" else "s"))
  if (files == 1L && isTRUE(x$exports$sessions < x$exports$saved_sessions)) {
    cat(sprintf(
      ", of the %d saved on the device: a selection",
      x$exports$saved_sessions
    ))
  }
  cat("\n")
  repeated <- sum(x$exports$sessions) - nrow(x$sessions)
  if (repeated > 0L) {
    cat(sprintf(
      "  %d session%s in more than one file, kept once\n",
      repeated, if (repeated == 1L) " was" else "s were"
    ))
  }
  tables <- setdiff(export_kinds()[[kind_format(x$kind)]]$tables, "sessions")
  rows <- vapply(tables, function(table) nrow(x[[table]]), integer(1))
  cat(sprintf(
    "  Other tables: %s%s\n",
    paste(sprintf("%s (%d rows)", tables, rows), collapse = ", "),
    if (is.null(x$codebook)) "" else ", and a codebook"
  ))
  invisible(x)
}

# ---------------------------------------------------------------------------

manifest_pattern <- "^(iat|tmt|decision-tasks)-export-[0-9]{8}-[0-9]{4}\\.json$"

kind_format <- function(kind) {
  kinds <- export_kinds()
  names(kinds)[vapply(kinds, function(k) k$kind, character(1)) == kind]
}

# The exports at a path: each is the zip or the folder that holds it and the
# name of its first file. A folder is not searched for zips here.
locate_exports <- function(path) {
  if (!is.character(path) || length(path) != 1L || is.na(path)) {
    stop("A path is one piece of text.", call. = FALSE)
  }
  if (!file.exists(path)) {
    stop(sprintf("There is no file or folder '%s'.", path), call. = FALSE)
  }
  if (dir.exists(path)) {
    type <- "folder"
    names <- list.files(path, all.files = TRUE)
  } else {
    type <- "zip"
    names <- zip_names(path)
  }
  # In a zip that a person made again from the opened folder, the files lie
  # inside a folder: the first file is known by the last part of its name.
  manifests <- names[grepl(manifest_pattern, basename(names))]
  if (type == "folder") {
    manifests <- manifests[manifests == basename(manifests)]
  }
  lapply(manifests, function(manifest) list(type = type, path = path, manifest = manifest))
}

# Every export in a folder: the opened exports in it and in the folders
# inside it, however deep, and the zips that lie there.
exports_within <- function(folder) {
  folders <- list.dirs(folder, full.names = TRUE, recursive = TRUE)
  zips <- list.files(folder, pattern = "\\.zip$", ignore.case = TRUE, full.names = TRUE, recursive = TRUE)
  unlist(lapply(c(folders, zips), locate_exports), recursive = FALSE)
}

zip_names <- function(path) {
  listing <- tryCatch(
    suppressWarnings(utils::unzip(path, list = TRUE)),
    error = function(e) NULL
  )
  if (is.null(listing)) {
    stop(sprintf(
      "'%s' cannot be opened as a zip file. If it was sent by email or a chat, it may have been cut short on the way.",
      path
    ), call. = FALSE)
  }
  listing$Name
}

# One export: its first file, its tables with their types, and where it came
# from. Stops when a file is not what the first file says.
read_one <- function(source, json) {
  label <- basename(source$path)
  if (source$type == "folder") {
    folder <- source$path
  } else {
    folder <- tempfile("opentests-")
    dir.create(folder)
    on.exit(unlink(folder, recursive = TRUE), add = TRUE)
    extract(source$path, source$manifest, folder, label)
  }

  info <- read_manifest(file.path(folder, basename(source$manifest)), label)
  kind <- export_kinds()[[info$format]]
  listed <- vapply(info$files, function(file) file$name, character(1))
  if (source$type == "zip") {
    inside <- dirname(source$manifest)
    entries <- if (inside == ".") listed else paste(inside, listed, sep = "/")
    missing <- !entries %in% zip_names(source$path)
    if (any(missing)) {
      stop(sprintf(
        "'%s' names the file '%s', which is not in it: the export is not complete.",
        label, listed[missing][1]
      ), call. = FALSE)
    }
    extract(source$path, entries, folder, label)
  }
  check_files(info$files, folder, label)

  the_file <- function(pattern, what) {
    match <- listed[grepl(pattern, listed)]
    if (length(match) != 1L) {
      stop(sprintf("'%s' has no %s.", label, what), call. = FALSE)
    }
    file.path(folder, match)
  }
  name_of <- function(table, extension) {
    sprintf("^%s-%s-.*\\.%s$", kind$prefix, table, extension)
  }

  codebook <- NULL
  if (any(grepl(name_of("codebook", "csv"), listed))) {
    codebook <- read_text_table(the_file(name_of("codebook", "csv"), "codebook"))
  }
  tables <- lapply(stats::setNames(kind$tables, kind$tables), function(table) {
    text <- read_text_table(the_file(name_of(table, "csv"), paste(table, "table")))
    if (!"session_id" %in% names(text)) {
      stop(sprintf("The %s table of '%s' has no column 'session_id'.", table, label), call. = FALSE)
    }
    convert_table(text, codebook, sprintf("the %s table of '%s'", table, label))
  })
  if (nrow(tables$sessions) != info$sessions) {
    stop(sprintf(
      "'%s' says that it holds %d sessions, and its sessions table has %d.",
      label, info$sessions, nrow(tables$sessions)
    ), call. = FALSE)
  }

  saved <- NULL
  if (json) {
    saved <- jsonlite::fromJSON(
      the_file(name_of("sessions", "json"), "file of saved sessions"),
      simplifyVector = FALSE
    )
  }
  list(
    kind = kind$kind, label = label, info = info,
    tables = tables, codebook = codebook, saved = saved
  )
}

extract <- function(zip, names, folder, label) {
  done <- tryCatch(
    suppressWarnings(utils::unzip(zip, files = names, exdir = folder, junkpaths = TRUE)),
    error = function(e) character(0)
  )
  if (length(done) != length(names)) {
    stop(sprintf(
      "A file of '%s' cannot be taken out of the zip: it may have been cut short on the way.",
      label
    ), call. = FALSE)
  }
}

# The first file of an export, checked for what the rest of the reading
# relies on.
read_manifest <- function(file, label) {
  info <- tryCatch(
    jsonlite::fromJSON(file, simplifyVector = FALSE),
    error = function(e) NULL
  )
  bad <- function(why) {
    stop(sprintf("The first file of '%s' %s.", label, why), call. = FALSE)
  }
  if (!is.list(info) || is.null(names(info))) {
    bad("cannot be read")
  }
  format <- info$format
  if (!is.character(format) || length(format) != 1L || !format %in% names(export_kinds())) {
    bad("does not name a kind of export this package knows")
  }
  version <- info$formatVersion
  if (!is.numeric(version) || length(version) != 1L) {
    bad("does not say which version of the format it is")
  }
  if (version > export_format_version) {
    stop(sprintf(
      "'%s' was written in version %s of the export format, and this package reads version %s. Install a newer version of the package.",
      label, version, export_format_version
    ), call. = FALSE)
  }
  if (!is.numeric(info$sessions) || length(info$sessions) != 1L) {
    bad("does not say how many sessions it holds")
  }
  proper <- function(file) {
    is.list(file) &&
      is.character(file$name) && length(file$name) == 1L &&
      grepl("^[A-Za-z0-9][A-Za-z0-9._-]*$", file$name) &&
      is.numeric(file$bytes) && length(file$bytes) == 1L &&
      is.character(file$sha256) && length(file$sha256) == 1L &&
      grepl("^[0-9a-f]{64}$", file$sha256)
  }
  if (!is.list(info$files) || length(info$files) == 0L ||
        !all(vapply(info$files, proper, logical(1)))) {
    bad("does not list its files with their sizes and fingerprints")
  }
  info
}

# Every file the export names is there, with the size and the SHA-256 the
# export gives for it.
check_files <- function(files, folder, label) {
  unchecked <- FALSE
  for (file in files) {
    here <- file.path(folder, file$name)
    if (!file.exists(here)) {
      stop(sprintf(
        "'%s' names the file '%s', which is not there: the export is not complete.",
        label, file$name
      ), call. = FALSE)
    }
    if (file.size(here) != file$bytes) {
      stop(sprintf(
        "'%s' of '%s' has %s bytes and the export says %s: the file was changed or cut short after the export.",
        file$name, label, format(file.size(here), scientific = FALSE),
        format(file$bytes, scientific = FALSE)
      ), call. = FALSE)
    }
    fingerprint <- sha256_file(here)
    if (is.na(fingerprint)) {
      unchecked <- TRUE
    } else if (fingerprint != file$sha256) {
      stop(sprintf(
        "'%s' of '%s' is not the file the app wrote: it was changed after the export (its SHA-256 is not the one the export gives).",
        file$name, label
      ), call. = FALSE)
    }
  }
  if (unchecked) {
    warning(
      "The files' sizes were checked and their fingerprints were not: that needs R 4.5 or later, or the package 'digest'.",
      call. = FALSE
    )
  }
  invisible(TRUE)
}

# The SHA-256 of a file in lowercase hexadecimal, or NA when this R cannot
# work one out.
sha256_file <- function(file) {
  tools <- asNamespace("tools")
  if (exists("sha256sum", envir = tools, inherits = FALSE)) {
    return(unname(get("sha256sum", envir = tools)(file)))
  }
  if (requireNamespace("digest", quietly = TRUE)) {
    return(digest::digest(file = file, algo = "sha256"))
  }
  NA_character_
}

# A table with every column as text, exactly as written: nothing becomes NA
# here, so that a word such as "NA" stays a word.
read_text_table <- function(file) {
  utils::read.csv(
    file,
    colClasses = "character", na.strings = character(0),
    check.names = FALSE, encoding = "UTF-8", stringsAsFactors = FALSE
  )
}

# Several exports of one kind as one: their tables put together, each session
# once, oldest first.
combine_exports <- function(parts) {
  kinds <- unique(vapply(parts, function(part) part$kind, character(1)))
  if (length(kinds) > 1L) {
    stop(sprintf(
      "The exports are of different tests (%s). Read each kind on its own.",
      paste(kinds, collapse = ", ")
    ), call. = FALSE)
  }
  tables <- export_kinds()[[kind_format(kinds)]]$tables

  # Which export a session is taken from: the first that holds it.
  owner <- character(0)
  for (i in seq_along(parts)) {
    ids <- parts[[i]]$tables$sessions$session_id
    if (anyDuplicated(ids)) {
      stop(sprintf("'%s' has a session twice.", parts[[i]]$label), call. = FALSE)
    }
    # Every row of another table belongs to a session of the same export.
    for (table in setdiff(tables, "sessions")) {
      stray <- setdiff(parts[[i]]$tables[[table]]$session_id, ids)
      if (length(stray) > 0L) {
        stop(sprintf(
          "The %s table of '%s' has rows of the session %s, which its sessions table does not have.",
          table, parts[[i]]$label, stray[1]
        ), call. = FALSE)
      }
    }
    known <- ids[ids %in% names(owner)]
    for (id in known) {
      first <- parts[[as.integer(owner[[id]])]]
      for (table in tables) {
        if (!same_session(first$tables[[table]], parts[[i]]$tables[[table]], id)) {
          stop(sprintf(
            "The session %s is in '%s' and in '%s', and the two do not say the same about it%s.",
            id, first$label, parts[[i]]$label,
            if (table == "sessions") "" else sprintf(" in the %s table", table)
          ), call. = FALSE)
        }
      }
    }
    new <- setdiff(ids, names(owner))
    owner[new] <- as.character(i)
  }

  result <- list(kind = kinds)
  for (table in tables) {
    kept <- lapply(seq_along(parts), function(i) {
      rows <- parts[[i]]$tables[[table]]
      rows[which(owner[rows$session_id] == as.character(i)), , drop = FALSE]
    })
    result[[table]] <- bind_rows(kept)
  }
  by_start <- order(result$sessions$started_at, result$sessions$session_id)
  result$sessions <- result$sessions[by_start, , drop = FALSE]
  for (table in setdiff(tables, "sessions")) {
    rows <- result[[table]]
    rows <- rows[order(match(rows$session_id, result$sessions$session_id)), , drop = FALSE]
    result[[table]] <- rows
  }
  for (table in tables) {
    rownames(result[[table]]) <- NULL
  }

  codebooks <- Filter(Negate(is.null), lapply(parts, function(part) part$codebook))
  if (length(codebooks) > 0L) {
    codebook <- do.call(rbind, codebooks)
    codebook <- codebook[!duplicated(codebook[c("file", "column")]), , drop = FALSE]
    rownames(codebook) <- NULL
    result$codebook <- codebook
  }
  result$exports <- do.call(rbind, lapply(parts, function(part) {
    info <- part$info
    text <- function(value) if (is.character(value) && length(value) == 1L) value else NA_character_
    data.frame(
      file = part$label,
      app = text(info$app),
      app_version = text(info$appVersion),
      app_build = text(info$appBuild),
      exported_at = as.POSIXct(text(info$exportedAt), format = "%Y-%m-%dT%H:%M:%OSZ", tz = "UTC"),
      sessions = as.integer(info$sessions),
      saved_sessions = if (is.numeric(info$savedSessions)) as.integer(info$savedSessions) else NA_integer_,
      selection = length(info$selection) > 0L,
      stringsAsFactors = FALSE
    )
  }))
  if (any(vapply(parts, function(part) !is.null(part$saved), logical(1)))) {
    saved <- unlist(lapply(parts, function(part) part$saved), recursive = FALSE)
    ids <- vapply(saved, function(session) as.character(session$id)[1], character(1))
    result$saved <- saved[match(result$sessions$session_id, ids)]
  }
  class(result) <- "opentests_export"
  result
}

# Whether two tables say the same about one session, in the columns both
# have: the same rows in the same order.
same_session <- function(one, other, id) {
  columns <- intersect(names(one), names(other))
  a <- one[one$session_id == id, columns, drop = FALSE]
  b <- other[other$session_id == id, columns, drop = FALSE]
  identical(lapply(a, as.character), lapply(b, as.character))
}

# Tables put one under the other. A column that one of them lacks, because a
# newer app writes more, is empty in its rows.
bind_rows <- function(tables) {
  columns <- unique(unlist(lapply(tables, names)))
  filled <- lapply(tables, function(table) {
    for (column in setdiff(columns, names(table))) {
      like <- Find(function(other) column %in% names(other), tables)[[column]]
      table[[column]] <- like[rep(NA_integer_, nrow(table))]
    }
    table[columns]
  })
  do.call(rbind, filled)
}
