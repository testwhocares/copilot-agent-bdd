@identity-matching @regression
Feature: Identity Matching Service
  As a downstream consumer of the identity matching API
  I want to correctly match identities across records
  So that duplicate profiles are detected and merged

  Background:
    Given the matching service is running
    And the matching thresholds are configured as:
      | algorithm     | threshold |
      | jaro_winkler  | 0.85      |
      | levenshtein   | 3         |
      | composite     | 0.75      |

  # ---------------------------------------------------------------------------
  # Happy path – exact match
  # ---------------------------------------------------------------------------

  @smoke @hard-match
  Scenario: Exact match on SSN and DOB returns high-confidence match
    Given a candidate record with:
      | field | value      |
      | name  | John Smith |
      | dob   | 1985-03-15 |
      | ssn   | 123-45-6789|
    When I submit the record for matching against the identity store
    Then the match result should be "MATCH"
    And the confidence score should be above 0.95
    And the matched identity ID should be returned

  # ---------------------------------------------------------------------------
  # Fuzzy name matching – Jaro-Winkler
  # ---------------------------------------------------------------------------

  @jaro-winkler @fuzzy-name
  Scenario: Name with slight transposition still matches
    Given a candidate record with:
      | field | value       |
      | name  | Jon Smyth   |
      | dob   | 1985-03-15  |
      | ssn   | 123-45-6789 |
    When I submit the record for matching against the identity store
    Then the match result should be "MATCH"
    And the Jaro-Winkler score for the name field should be above 0.85

  @jaro-winkler @fuzzy-name
  Scenario: Name with extra characters does not match below threshold
    Given a candidate record with:
      | field | value        |
      | name  | Johnathan B. |
      | dob   | 1985-03-15   |
      | ssn   | 123-45-6789  |
    When I submit the record for matching against the identity store
    Then the Jaro-Winkler score for the name field should be below 0.85
    And the match result should depend on composite score

  @jaro-winkler @scenario-outline
  Scenario Outline: Fuzzy name variations are handled correctly
    Given a candidate record with name "<name>", dob "1985-03-15", ssn "123-45-6789"
    When I submit the record for matching
    Then the match result should be "<expected_result>"

    Examples:
      | name         | expected_result |
      | John Smith   | MATCH           |
      | Jon Smith    | MATCH           |
      | John Smyth   | MATCH           |
      | Johnathan    | NO_MATCH        |
      | Jane Smith   | NO_MATCH        |

  # ---------------------------------------------------------------------------
  # Levenshtein distance
  # ---------------------------------------------------------------------------

  @levenshtein
  Scenario: Address with minor spelling error is matched within edit distance 3
    Given a candidate record with:
      | field   | value           |
      | name    | John Smith      |
      | dob     | 1985-03-15      |
      | address | 123 Main Streeet|
    When I submit the record for matching against the identity store
    Then the Levenshtein distance for the address field should be at most 3
    And the match result should be "MATCH"

  @levenshtein
  Scenario: Address with large edit distance is not matched
    Given a candidate record with:
      | field   | value       |
      | name    | John Smith  |
      | dob     | 1985-03-15  |
      | address | 456 Elm Ave |
    When I submit the record for matching against the identity store
    Then the Levenshtein distance for the address field should be above 3
    And the address field should not contribute to the match

  # ---------------------------------------------------------------------------
  # Hard match – SSN / DOB
  # ---------------------------------------------------------------------------

  @hard-match @ssn
  Scenario: Mismatched SSN prevents match regardless of name similarity
    Given a candidate record with:
      | field | value       |
      | name  | John Smith  |
      | dob   | 1985-03-15  |
      | ssn   | 999-99-9999 |
    When I submit the record for matching against the identity store
    Then the match result should be "NO_MATCH"
    And the reason should include "SSN mismatch"

  @hard-match @dob
  Scenario: Mismatched DOB prevents match even with identical name and SSN prefix
    Given a candidate record with:
      | field | value       |
      | name  | John Smith  |
      | dob   | 1990-01-01  |
      | ssn   | 123-45-6789 |
    When I submit the record for matching against the identity store
    Then the match result should be "NO_MATCH"
    And the reason should include "DOB mismatch"

  # ---------------------------------------------------------------------------
  # Edge cases
  # ---------------------------------------------------------------------------

  @edge-case @empty-fields
  Scenario: Record with null SSN falls back to name and DOB matching
    Given a candidate record with:
      | field | value      |
      | name  | John Smith |
      | dob   | 1985-03-15 |
      | ssn   |            |
    When I submit the record for matching against the identity store
    Then the matching should proceed using name and DOB only
    And the composite score should reflect the reduced confidence

  @edge-case @threshold-boundary
  Scenario: Composite score exactly at threshold returns POSSIBLE_MATCH
    Given a candidate record that produces a composite score of exactly 0.75
    When I submit the record for matching against the identity store
    Then the match result should be "POSSIBLE_MATCH"
    And the result should require manual review
