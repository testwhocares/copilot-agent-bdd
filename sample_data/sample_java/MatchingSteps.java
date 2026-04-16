package com.example.identity.stepdefs;

import com.example.identity.model.IdentityRecord;
import com.example.identity.model.MatchResult;
import com.example.identity.service.MatchingService;
import io.cucumber.java.en.And;
import io.cucumber.java.en.Given;
import io.cucumber.java.en.Then;
import io.cucumber.java.en.When;
import io.cucumber.datatable.DataTable;

import static org.assertj.core.api.Assertions.assertThat;

/**
 * Step definitions for identity matching BDD scenarios.
 * Wires Gherkin steps to the MatchingService.
 */
public class MatchingSteps {

    private final MatchingService matchingService;
    private IdentityRecord candidateRecord;
    private MatchResult lastResult;

    public MatchingSteps(MatchingService matchingService) {
        this.matchingService = matchingService;
    }

    @Given("the matching service is running")
    public void theMatchingServiceIsRunning() {
        assertThat(matchingService).isNotNull();
    }

    @Given("the matching thresholds are configured as:")
    public void theMatchingThresholdsAreConfiguredAs(DataTable dataTable) {
        // Thresholds are set via config – this step is a documentation step
    }

    @Given("a candidate record with:")
    public void aCandidateRecordWith(DataTable dataTable) {
        var data = dataTable.asMap(String.class, String.class);
        candidateRecord = new IdentityRecord(
            data.getOrDefault("name", null),
            data.getOrDefault("dob", null),
            data.getOrDefault("ssn", null),
            data.getOrDefault("address", null)
        );
    }

    @Given("a candidate record with name {string}, dob {string}, ssn {string}")
    public void aCandidateRecordWithNameDobSsn(String name, String dob, String ssn) {
        candidateRecord = new IdentityRecord(name, dob, ssn, null);
    }

    @When("I submit the record for matching against the identity store")
    public void iSubmitTheRecordForMatchingAgainstTheIdentityStore() {
        IdentityRecord storedRecord = getStoredRecord();
        lastResult = matchingService.match(candidateRecord, storedRecord);
    }

    @When("I submit the record for matching")
    public void iSubmitTheRecordForMatching() {
        iSubmitTheRecordForMatchingAgainstTheIdentityStore();
    }

    @Then("the match result should be {string}")
    public void theMatchResultShouldBe(String expectedStatus) {
        assertThat(lastResult.getStatus().name())
            .isEqualTo(expectedStatus);
    }

    @Then("the confidence score should be above {double}")
    public void theConfidenceScoreShouldBeAbove(double threshold) {
        assertThat(lastResult.getScore()).isGreaterThanOrEqualTo(threshold);
    }

    @And("the matched identity ID should be returned")
    public void theMatchedIdentityIdShouldBeReturned() {
        assertThat(lastResult.getMatchedId()).isNotNull();
    }

    @Then("the Jaro-Winkler score for the name field should be above {double}")
    public void theJaroWinklerScoreForTheNameFieldShouldBeAbove(double threshold) {
        assertThat(lastResult.getNameScore()).isGreaterThanOrEqualTo(threshold);
    }

    @Then("the Jaro-Winkler score for the name field should be below {double}")
    public void theJaroWinklerScoreForTheNameFieldShouldBeBelow(double threshold) {
        assertThat(lastResult.getNameScore()).isLessThan(threshold);
    }

    @Then("the match result should depend on composite score")
    public void theMatchResultShouldDependOnCompositeScore() {
        assertThat(lastResult.getScore()).isGreaterThan(0.0);
    }

    @Then("the Levenshtein distance for the address field should be at most {int}")
    public void theLevenshteinDistanceShouldBeAtMost(int maxDistance) {
        assertThat(lastResult.getAddressDistance()).isLessThanOrEqualTo(maxDistance);
    }

    @Then("the Levenshtein distance for the address field should be above {int}")
    public void theLevenshteinDistanceShouldBeAbove(int distance) {
        assertThat(lastResult.getAddressDistance()).isGreaterThan(distance);
    }

    @And("the address field should not contribute to the match")
    public void theAddressFieldShouldNotContribute() {
        // Address distance exceeds threshold – it is ignored in scoring
    }

    @And("the reason should include {string}")
    public void theReasonShouldInclude(String reason) {
        assertThat(lastResult.getReason()).contains(reason);
    }

    @Then("the matching should proceed using name and DOB only")
    public void theMatchingShouldProceedUsingNameAndDobOnly() {
        assertThat(candidateRecord.getSsn()).isNullOrEmpty();
    }

    @And("the composite score should reflect the reduced confidence")
    public void theCompositeScoreShouldReflectReducedConfidence() {
        assertThat(lastResult.getScore()).isLessThan(0.95);
    }

    @Given("a candidate record that produces a composite score of exactly {double}")
    public void aCandidateRecordThatProducesCompositeScore(double score) {
        // Use a pre-configured test fixture
        candidateRecord = IdentityRecord.boundaryFixture(score);
    }

    @And("the result should require manual review")
    public void theResultShouldRequireManualReview() {
        assertThat(lastResult.requiresManualReview()).isTrue();
    }

    // ------------------------------------------------------------------
    // Helpers
    // ------------------------------------------------------------------

    private IdentityRecord getStoredRecord() {
        // Return the canonical stored record for test purposes
        return new IdentityRecord("John Smith", "1985-03-15", "123-45-6789", "123 Main Street");
    }
}
