@research
Feature: Collecting data in research mode
  In research mode every finished session is kept on the device with its
  trials and response times, the researcher decides whether the participant
  sees the score, and the data can be exported. Outside research mode the
  app keeps nothing.

  @smoke
  Scenario: A session is saved, the score stays hidden and the data can be exported
    Given the app runs short sessions in English
    When I open the settings
    And I turn on research mode
    And I close the settings
    And I enter the participant name "P01"
    And I start the test
    And I complete every block, correcting my mistakes
    Then I have answered 22 trials
    And the result page shows "Thank you!"
    And the result page does not show "D-score"
    When I close the results
    And I open the settings
    And I open the saved sessions
    Then there is 1 saved session
    And the saved sessions list "P01" for "Gender – Career IAT" with a D-score
    When I open the saved session of "P01"
    Then I see the text "Scored trials"
    And I see the text "First pairing"
    When I go back
    And I export the saved sessions
    Then the share sheet offers the exported files

  Scenario: The researcher labels the time point of the sessions
    Given the app runs short sessions in English
    When I open the settings
    And I turn on research mode
    And I close the settings
    Then the start screen shows no time point
    When I open the settings
    And I set the time point to "before"
    And I close the settings
    Then the start screen shows the time point "before"
    When I enter the participant name "P03"
    And I start the test
    And I complete every block, correcting my mistakes
    Then the result page shows "Thank you!"
    When I close the results
    And I open the settings
    And I open the saved sessions
    And I open the saved session of "P03"
    Then the session details show "Time point" as "before"
    And further down I see the text "D of odd and even trials"

  Scenario: The first pairing follows the participant code
    Given the app runs short sessions in English
    When I open the settings
    And I turn on research mode
    And I set the first pairing to "From the participant code"
    Then the first pairing is set to "From the participant code"
    When I close the settings
    And I enter the participant name "P01"
    And I start the test
    And I complete every block, correcting my mistakes
    And I close the results
    And I enter the participant name "P02"
    And I start the test
    And I complete every block, correcting my mistakes
    And I close the results
    And I open the settings
    And I open the saved sessions
    And I open the saved session of "P01"
    Then the session details show "First pairing" as "Male + Career"
    When I go back
    And I open the saved session of "P02"
    Then the session details show "First pairing" as "Male + Family"

  @keyboard
  Scenario: The participant answers with a keyboard
    Given the app runs short sessions in English with a keyboard
    When I open the settings
    And I turn on research mode
    And I choose to take the answers from the keyboard
    And I close the settings
    Then the start screen says that the keyboard answers
    When I enter the participant name "P05"
    And I start the test
    Then the instructions say which keys to press
    When I continue
    And I wait for a word
    Then the trial screen passes the accessibility audit
    When I tap where the left button would be
    Then the word is still there and no mistake is shown
    When I complete every block with the keyboard, correcting my mistakes
    Then I have answered 22 trials
    And the result page shows "Thank you!"
    When I close the results
    And I open the settings
    And I open the saved sessions
    And I open the saved session of "P05"
    Then the session details show "Answers" as "Keyboard"

  @keyboard
  Scenario: A session answered with the keyboard does not start without one
    Given the app runs short sessions in English
    When I open the settings
    And I turn on research mode
    And I choose to take the answers from the keyboard
    And I close the settings
    And I start the test
    Then an alert says "No keyboard connected"
    When I close the alert
    Then the start screen says that the keyboard answers

  Scenario: Another test in Italian, with the score shown to the participant
    Given the app runs short sessions in Italian
    When I choose the test "IAT Genere – Scienze"
    And I open the settings
    And I turn on research mode
    And I let the participant see the score
    And I close the settings
    And I enter the participant name "P02"
    And I start the test
    And I complete every block, correcting my mistakes
    Then the result page shows "Il punteggio che hai ottenuto (D-score) è"
    And the result page shows a D-score with 3 decimals
    When I close the results
    And I open the settings
    And I open the saved sessions
    Then the saved sessions list "P02" for "IAT Genere – Scienze" with a D-score
    When I delete all saved sessions
    Then I see the text "Nessuna sessione salvata"

  Scenario: Outside research mode nothing is saved
    Given the app runs short sessions in English
    When I choose the test "Flowers – Insects IAT"
    And I enter the participant name "Visitor"
    And I start the test
    And I complete every block, correcting my mistakes
    Then the result page shows "Your IAT score (D-score) is"
    And the result page shows a D-score with 3 decimals
    When I close the results
    And I open the settings
    Then I do not see the text "Saved sessions"
