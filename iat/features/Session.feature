@session @slow
Feature: Taking the Implicit Association Test
  A participant sorts words into categories through 7 blocks
  and then sees an IAT score (D-score) with a short interpretation.

  Scenario Outline: A participant completes a full session in <language> and gets a D-score
    Given the app is launched in <language>
    When I enter the participant name "UITest"
    And I start the test
    And I complete every block, correcting my mistakes
    Then I have answered 180 trials
    And the result page shows "<score heading>"
    And the result page shows "UITest"
    And the result page shows a D-score with 3 decimals
    And the result page does not show "<not valid>"
    When I close the results
    Then I see the text "<prompt>"

    Examples:
      | language | score heading                             | not valid        | prompt                             |
      | English  | Your IAT score (D-score) is               | Test not valid   | Enter the name of the participant: |
      | Italian  | Il punteggio che hai ottenuto (D-score) è | Prova non valida | Inserire il nome del partecipante: |

  @smoke
  Scenario: The result places the score on a scale and says what one score cannot tell
    Given the app runs short sessions in English
    When I enter the participant name "UITest"
    And I start the test
    And I complete every block, correcting my mistakes
    Then I have answered 22 trials
    And the result page shows a D-score with 3 decimals
    And the result page shows the score scale from "Female + Career" to "Male + Career"
    And the result page shows "describes this session only"
