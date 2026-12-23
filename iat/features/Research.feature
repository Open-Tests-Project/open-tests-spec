@smoke @research
Feature: Choosing the test and research mode
  A researcher chooses which IAT to give and can turn on research mode,
  which saves every finished session on the device, ready to export.

  Scenario: The start screen offers every bundled test
    Given the app is launched in English
    Then I see the text "Gender - Career IAT"
    When I choose the test "Gender – Science IAT"
    Then I see the text "Gender - Science IAT"
    When I choose the test "Flowers – Insects IAT"
    Then I see the text "Flowers - Insects IAT"

  Scenario: The chosen test is remembered
    Given the app is launched in English
    When I choose the test "Flowers – Insects IAT"
    And I restart the app
    Then I see the text "Flowers - Insects IAT"

  Scenario: Research mode is off until a researcher turns it on
    Given the app is launched in English
    Then I see the text "Gender - Career IAT"
    And the start screen does not show research mode
    When I open the settings
    Then I do not see the text "Saved sessions"
    When I turn on research mode
    Then I see the text "Show the score to the participant"
    And the first pairing is set to "Random"
    When I open the saved sessions
    Then I see the text "No saved sessions"
    When I go back
    And I close the settings
    Then the start screen shows research mode

  Scenario: The settings speak the device language
    Given the app is launched in Italian
    When I open the settings
    Then I see the text "Modalità ricerca"
    When I turn on research mode
    Then I see the text "Mostra il punteggio al partecipante"
