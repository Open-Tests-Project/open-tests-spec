@smoke @screens
Feature: Start screen and information
  Before taking the test, a participant can read what the IAT is
  and the licence of the app.

  Scenario Outline: The app speaks the device language
    Given the app is launched in <language>
    Then I see the text "<prompt>"
    And I see the "<start>" button

    Examples:
      | language | prompt                             | start  |
      | English  | Enter the name of the participant: | Start  |
      | Italian  | Inserire il nome del partecipante: | Inizio |

  Scenario: Reading the information page and the licence
    Given the app is launched in English
    When I open the info page
    Then the info page says "Implicit Association Test (IAT)"
    When I open the licence
    Then I see an alert titled "MIT License"
    When I close the alert
    Then no alert is shown

  Scenario Outline: The information page says whose app this is
    Given the app is launched in <language>
    When I open the info page
    Then the info page says "<contact>"
    And the info page ends with the line "<line>" above the app's version

    Examples:
      | language | contact                                               | line                           |
      | English  | If you do not use GitHub, write to zsimolabs@gmail.com. | Part of the Open Tests Project |
      | Italian  | Se non usi GitHub, scrivi a zsimolabs@gmail.com.        | Parte dell'Open Tests Project  |
