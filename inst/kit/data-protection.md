# Data protection: what the apps do with the data of a study

*A sheet for an ethics board or a data-protection officer. Fill in what is
in [square brackets], delete this line and the notes marked "Note", and
attach it to your application.*

**Study:** [title]. **Responsible researcher:** [name, institution].
**Apps and versions:** [for example: IAT for iOS 2.1.1].

## In short

- The apps save the sessions of the study on the device and nowhere else.
- They have no accounts, no server, no analytics and no advertising, and
  they send nothing over the network. The Android apps do not even ask for
  the permission to use it.
- A session leaves the device in one way only: the researcher exports it.
- The people who make the apps receive no data and cannot reach the devices.

## What is saved for each session

| | Saved |
|---|---|
| The participant | A code the researcher types. [We use codes, not names.] |
| The session | The date and time it began and ended, the test and its language, the settings of the study, and a time point if the researcher sets one |
| The answers, IAT | Every trial: the word or picture, the response time, the errors; the score |
| The answers, trail making | The time of every circle, the mistakes, the interruptions, every touch and the line that was drawn; the hand used, only if the researcher records it |
| The device | Its model, the version of its system and of the app, the app's measurement version (a number that says whether the app measured in the same way), the size of the screen and of the text |

Nothing else is recorded: no location, no contacts, no sound, no camera,
and no identifier of the device or of its owner.

## Where it is kept

| | iPhone and iPad | Android |
|---|---|---|
| Place | The app's own storage, which other apps cannot read | The same |
| Encryption | The files are encrypted while the device is locked, when it has a passcode | That of the device |
| Backups of the device | Not in them, from IAT 2.1.1 and trail making 1.0.1 | Not in them |

[The devices of the study have a passcode and belong to the institution.]

## How it leaves the device

The researcher chooses the sessions and exports them as one zip file of
tables, through the system's share menu, to a place the researcher chooses:
[where]. The file lists its own contents with a checksum of each, so that a
damaged or altered file is noticed. From that moment the file is in the
researcher's care: [where it is stored, who can open it, for how long].

## Deleting

The researcher can delete one session or all of them in the app; removing
the app deletes them all. To withdraw a participant, the researcher deletes
the sessions with that code on the device and in the exported files.
[How a participant asks for it, and until when.]

## What to know

- **The data are pseudonymous, not anonymous**, as long as a list joins the
  codes to people. [Where that list is kept, apart from the data, and when
  it is destroyed.]
- **A device that is lost or reset loses the sessions not yet exported.**
  [We export at the end of every day.]
- **The last exported file is in the app's temporary storage** until the
  next export. On iPhone and iPad the app removes it when sessions are
  deleted and each time it starts (IAT from 2.1.1, trail making from 1.0.1);
  on Android, each time it starts afresh. Earlier versions left it there
  until the next export or until the app was removed. [At the end of the
  study we remove the app from the devices.]
- **Earlier versions for iPhone and iPad** (IAT 2.1, trail making 1.0) left
  the saved sessions in the backups of the device. A backup made with them
  holds those sessions until the device replaces it.

*Note: this sheet says what the apps do, checked in their code on
29 December 2026. It is not legal advice. Who is responsible for the data
under the rules that apply to you, such as the GDPR, is for you and your
institution to settle; the project receives no data. The code is public:
<https://github.com/Open-Tests-Project>.*
