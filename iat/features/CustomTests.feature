@research @import
Feature: Tests a researcher adds from a file
  A researcher can add their own test to the app from a definition file, or
  from a study file that also carries the research settings. The app checks
  the file and says what is wrong with it; a file with mistakes changes nothing.

  Scenario: An imported test is given like the built-in ones and its sessions are saved
    Given the app runs short sessions in English with the file "coffee-tea.json" to import
    When I open the settings
    And I import the test file
    Then I see an alert titled "Test imported"
    And the alert says "“Coffee – Tea IAT (example)” is now the selected test."
    When I dismiss the alert
    Then the settings list the imported test "Coffee – Tea IAT (example)"
    When I turn on research mode
    And I close the settings
    Then I see the text "Coffee - Tea IAT"
    When I enter the participant name "P10"
    And I start the test
    And I complete every block, correcting my mistakes
    Then I have answered 22 trials
    And the result page shows "Thank you!"
    When I close the results
    And I open the settings
    And I open the saved sessions
    Then the saved sessions list "P10" for "Coffee – Tea IAT (example)" with a D-score

  @smoke
  Scenario: A study file sets the device up for the study
    Given the app runs short sessions in English with the file "coffee-tea-study.json" to import
    When I open the settings
    And I import the test file
    Then I see an alert titled "Apply the study's settings?"
    And the alert says "Show the score to the participant: No"
    And the alert says "First pairing: Coffee + Good first"
    When I apply the study's settings
    Then research mode is on
    And the first pairing is set to "Coffee + Good first"
    When I close the settings
    Then the start screen shows research mode
    And I see the text "Coffee - Tea IAT"

  @smoke
  Scenario: A file with mistakes is refused, with the reasons
    Given the app runs short sessions in English with the file "test-with-mistakes.json" to import
    When I open the settings
    And I import the test file
    Then I see an alert titled "This file can't be used"
    And the alert says "the id “Coffee Tea” must be 1 to 64 lowercase letters"
    And the alert says "block 4: 42 trials can't be split evenly over 4 categories"
    When I dismiss the alert
    Then the settings list no imported test
    When I close the settings
    Then I see the text "Gender - Career IAT"

  @pictures
  Scenario: A test with pictures shows them one at a time
    Given the app runs short sessions in English with the file "shapes-pictures.json" to import
    When I open the settings
    And I import the test file
    Then I see an alert titled "Test imported"
    When I dismiss the alert
    And I turn on research mode
    And I close the settings
    Then I see the text "Round - Angular shapes IAT"
    When I enter the participant name "P11"
    And I start the test
    And I continue
    Then a picture is shown
    And the trial screen passes the accessibility audit
    When I complete every block, correcting my mistakes
    Then I have answered 22 trials
    And the result page shows "Thank you!"
    When I close the results
    And I open the settings
    And I open the imported test "Round – Angular shapes IAT (pictures)"
    Then the page says "A lightning bolt"

  @smoke
  Scenario: An imported test stays after a restart and can be removed
    Given the app runs short sessions in English with the file "coffee-tea.json" to import
    When I open the settings
    And I import the test file
    And I dismiss the alert
    And I close the settings
    And I restart the app
    Then I see the text "Coffee - Tea IAT"
    When I open the settings
    And I open the imported test "Coffee – Tea IAT (example)"
    Then the page says "example-coffee-tea"
    And the page shows the file's fingerprint
    When I remove the imported test
    Then the settings list no imported test
    When I close the settings
    Then I see the text "Gender - Career IAT"

  Scenario: A Single-Target IAT shows one category with two attributes
    Given the app runs short sessions in English with the file "coffee-single-target.json" to import
    When I open the settings
    And I import the test file
    And I dismiss the alert
    And I turn on research mode
    And I let the participant see the score
    And I close the settings
    Then I see the text "Coffee Single-Target IAT"
    When I enter the participant name "P11"
    And I start the test
    And I complete every block, correcting my mistakes
    Then I have answered 14 trials
    And the result page shows a D-score with 3 decimals
    And the result page shows "automatic attitude toward Coffee."
    When I close the results
    And I open the settings
    And I open the saved sessions
    Then the saved sessions list "P11" for "Coffee Single-Target IAT (example)" with a D-score
