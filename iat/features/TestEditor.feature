@editor
Feature: Writing a test in the app
  A researcher writes a test of their own in the settings, or changes a copy
  of an existing one, without a computer and without writing a file by hand.
  The editor says what is still missing and saves only a test that works.

  @smoke
  Scenario: A Single-Target IAT is written from a blank test and given
    Given the app runs short sessions in English
    When I open the settings
    And I start a new single-target test
    Then I cannot save the test
    When I name the test "Tea study"
    And I fill category 1 with the label "Tea" and the words "Assam, Sencha, Matcha"
    And I fill category 2 with the label "Good" and the words "Joy, Love"
    And I fill category 3 with the label "Bad" and the words "Evil, Hurt"
    Then the editor says the test can be saved
    When I save the test
    Then the settings list the imported test "Tea study"
    When I turn on research mode
    And I let the participant see the score
    And I close the settings
    Then I see the text "Tea study"
    When I enter the participant name "P21"
    And I start the test
    And I complete every block, correcting my mistakes
    Then I have answered 14 trials
    And the result page shows "of Tea with"
    When I close the results
    And I open the settings
    And I open the saved sessions
    Then the saved sessions list "P21" for "Tea study" with a D-score

  # Only the middle of the row opened the menu until 27 December 2026.
  @smoke
  Scenario: The whole row of a new test opens its menu
    Given the app runs short sessions in English
    When I open the settings
    Then every edge of the row of a new test opens the menu

  @smoke
  Scenario: Mistakes are pointed out and keep the test from being saved
    Given the app runs short sessions in English
    When I open the settings
    And I start a new standard test
    And I name the test "Drinks"
    And I fill category 1 with the label "Tea" and the words "Assam, Joy"
    And I fill category 2 with the label "Coffee" and the words "Latte, Mocha"
    And I fill category 3 with the label "Good" and the words "Joy, Love"
    Then the editor lists the problem "“Joy” is in both Tea and Good."
    And the editor lists the problem "Attribute 2 has no label."
    And I cannot save the test

  Scenario: A copy of a test is changed, tried and saved
    Given the app runs short sessions in English
    When I open the settings
    And I turn on research mode
    And I start a copy of "Flowers – Insects IAT"
    And I fill category 1 with the label "Trees" and the words "Oak, Pine, Elm"
    Then the editor says the test can be saved
    When I try the test
    And I complete every block, correcting my mistakes
    Then I have answered 22 trials
    And the result page shows a D-score with 3 decimals
    When I close the results
    And I save the test
    And I open the imported test "Flowers – Insects IAT (copy)"
    Then the page says "flowers-insects-iat-copy"
    And the page says "Trees"
    And the page says "Oak, Pine, Elm"
    When I go back
    Then no session has been saved

  @pictures
  Scenario: Pictures are added to a test, named, removed and shown in a session
    Given the app runs short sessions in English with a picture to add
    When I open the settings
    And I start a new single-target test
    And I name the test "Fruit"
    And I fill category 2 with the label "Good" and the words "Joy, Love"
    And I fill category 3 with the label "Bad" and the words "Evil, Hurt"
    And I open category 1 and label it "Fruit"
    And I add the picture to the category
    Then the category lists the picture "test-picture"
    When I add the picture to the category
    Then the category lists the picture "test-picture-2"
    When I open the picture "test-picture-2"
    Then the picture is 720 pixels wide and 480 high
    When I name the picture "Red Apple"
    Then the data will call the picture "red-apple"
    When I go back
    And I open the picture "red-apple"
    And I name the picture "test-picture"
    Then the picture cannot take that name
    And the data will call the picture "red-apple"
    When I name the picture "cherry"
    And I describe the picture as "A red cherry"
    And I go back
    Then the category lists the picture "cherry" as "A red cherry"
    When I open the picture "test-picture"
    And I remove the picture
    Then the category does not list the picture "test-picture"
    And the category lists the picture "cherry"
    When I go back
    Then the editor says the test can be saved
    When I try the test
    And I complete every block, correcting my mistakes
    Then I have answered 14 trials
    When I close the results
    And I save the test
    And I open the imported test "Fruit"
    Then the page says "A red cherry"

  Scenario: A test on the device is edited in place
    Given the app runs short sessions in English with the file "coffee-tea.json" to import
    When I open the settings
    And I import the test file
    And I dismiss the alert
    And I open the imported test "Coffee – Tea IAT (example)"
    And I edit the imported test
    And I set the version to "1.1.0"
    And I save the test
    Then the page shows the file's fingerprint
    When I go back
    Then the settings list the imported test "Coffee – Tea IAT (example)" in version "1.1.0"

  Scenario: The editor in Italian
    Given the app runs short sessions in Italian
    When I open the settings
    And I start a new single-target test
    And I name the test "Studio sul tè"
    And I fill category 1 with the label "Tè" and the words "Assam, Sencha"
    And I fill category 2 with the label "Positivo" and the words "Gioia, Amore"
    Then the editor lists the problem "Attributo 2 non ha un'etichetta."
    When I fill category 3 with the label "Negativo" and the words "Male, Dolore"
    Then the editor says the test can be saved
    When I save the test
    Then the settings list the imported test "Studio sul tè"
    When I close the settings
    Then I see the text "Studio sul tè"
    When I start the test
    And I complete every block, correcting my mistakes
    Then I have answered 14 trials
    And the result page shows the score scale from "Tè + Negativo" to "Tè + Positivo"

  @stress
  Scenario: A label and words typed in a hurry keep all their letters
    Given the app runs short sessions in English
    When I open the settings
    And I start a new standard test
    Then category 1 keeps its label and words when it is filled 12 times in a row

  # Each screen is audited as it opens. Scrolled part of the way, a form has
  # rows cut by the edge of the screen, which the audit reports as clipped.
  # On iPad the steps run without the audit (see the step's comment).
  # The screens of a category's pictures and of one picture are not audited:
  # there the audit reports the text size of rows and notes that do grow with
  # it, as pictures taken at a large accessibility size showed (24 December 2026).
  # The audit's own check of the text size is left out of these steps: it does
  # not give the same answer twice on these forms. The next scenario measures
  # what it was there for.
  @accessibility
  Scenario: The editor's screens pass the accessibility audit on iPhone
    Given the app runs short sessions in English
    When I open the settings
    And I start a new standard test
    Then on iPhone the screen passes the accessibility audit
    When I name the test "Drinks"
    And I open "Languages" in the editor
    Then on iPhone the screen passes the accessibility audit
    When I go back
    And I open "Result" in the editor
    Then on iPhone the screen passes the accessibility audit

  # A text of a fixed size would be as tall at the largest text size as at
  # the default one. The app is started twice, once at each size.
  @accessibility
  Scenario: The editor's texts grow with the text size
    Given the app runs short sessions in English
    When I open the settings
    And I start a new standard test
    Then I note how tall the editor's texts are
    Given the app runs short sessions in English at the largest text size
    When I open the settings
    And I start a new standard test
    Then the editor's texts are taller than noted
