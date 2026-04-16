package com.example.identity.service;

import com.example.identity.model.IdentityRecord;
import com.example.identity.model.MatchResult;
import com.example.identity.model.MatchResultStatus;

/**
 * MatchingService
 *
 * Orchestrates the identity-matching pipeline.
 * Combines results from multiple matching algorithms into a composite score.
 * Decision is made based on configurable thresholds.
 */
public class MatchingService {

    private static final double COMPOSITE_THRESHOLD = 0.75;
    private static final double POSSIBLE_MATCH_LOWER = 0.60;

    private final JaroWinklerMatcher jaroWinklerMatcher;
    private final LevenshteinMatcher levenshteinMatcher;
    private final HardMatcher hardMatcher;

    // Score weights
    private static final double NAME_WEIGHT = 0.40;
    private static final double DOB_WEIGHT  = 0.30;
    private static final double SSN_WEIGHT  = 0.30;

    public MatchingService(
            JaroWinklerMatcher jaroWinklerMatcher,
            LevenshteinMatcher levenshteinMatcher,
            HardMatcher hardMatcher) {
        this.jaroWinklerMatcher = jaroWinklerMatcher;
        this.levenshteinMatcher = levenshteinMatcher;
        this.hardMatcher = hardMatcher;
    }

    /**
     * Match a candidate record against a stored identity record.
     *
     * @param candidate  incoming record to be matched
     * @param stored     existing record in the identity store
     * @return           MatchResult with status and composite score
     */
    public MatchResult match(IdentityRecord candidate, IdentityRecord stored) {

        // --- SSN hard match (deterministic gate) ---
        if (candidate.getSsn() != null && stored.getSsn() != null) {
            boolean ssnMatch = hardMatcher.matchSsn(candidate.getSsn(), stored.getSsn());
            if (!ssnMatch) {
                return MatchResult.noMatch("SSN mismatch");
            }
        }

        // --- DOB hard match ---
        if (candidate.getDob() != null && stored.getDob() != null) {
            boolean dobMatch = hardMatcher.matchDob(candidate.getDob(), stored.getDob());
            if (!dobMatch) {
                return MatchResult.noMatch("DOB mismatch");
            }
        }

        // --- Fuzzy name matching (Jaro-Winkler) ---
        double nameScore = jaroWinklerMatcher.similarity(
                candidate.getFullName(), stored.getFullName());

        // --- Composite score computation ---
        double compositeScore = computeScore(nameScore, candidate, stored);

        return buildResult(compositeScore);
    }

    /**
     * Compute weighted composite score.
     * SSN and DOB contribute 1.0 if matched (already validated above).
     */
    double computeScore(double nameScore, IdentityRecord candidate, IdentityRecord stored) {
        double dobScore  = (candidate.getDob() != null) ? 1.0 : 0.5;
        double ssnScore  = (candidate.getSsn() != null) ? 1.0 : 0.5;

        return (nameScore * NAME_WEIGHT)
             + (dobScore  * DOB_WEIGHT)
             + (ssnScore  * SSN_WEIGHT);
    }

    private MatchResult buildResult(double score) {
        if (score >= COMPOSITE_THRESHOLD) {
            return MatchResult.match(score);
        } else if (score >= POSSIBLE_MATCH_LOWER) {
            return MatchResult.possibleMatch(score);
        } else {
            return MatchResult.noMatch("Composite score below threshold: " + score);
        }
    }
}
