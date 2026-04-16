package com.example.identity.service;

import java.time.LocalDate;

/**
 * HardMatcher
 *
 * Performs deterministic exact matching on high-confidence fields:
 *   - SSN (Social Security Number)
 *   - DOB (Date of Birth)
 *
 * A hard match failure is a definitive NO_MATCH signal regardless
 * of other algorithm scores. These fields are normalised before
 * comparison to eliminate formatting differences.
 */
public class HardMatcher {

    /**
     * Match two SSN values.
     * Normalises by stripping hyphens and spaces before comparison.
     */
    public boolean matchSsn(String ssn1, String ssn2) {
        if (ssn1 == null || ssn2 == null) return false;
        return normaliseSsn(ssn1).equals(normaliseSsn(ssn2));
    }

    /**
     * Match two Date-of-Birth values.
     * Accepts ISO-8601 (YYYY-MM-DD) format.
     */
    public boolean matchDob(String dob1, String dob2) {
        if (dob1 == null || dob2 == null) return false;
        try {
            LocalDate d1 = LocalDate.parse(dob1.trim());
            LocalDate d2 = LocalDate.parse(dob2.trim());
            return d1.equals(d2);
        } catch (Exception e) {
            // Fall back to string comparison if parsing fails
            return dob1.trim().equals(dob2.trim());
        }
    }

    /**
     * Match two National ID strings (generic exact match with normalisation).
     */
    public boolean matchNationalId(String id1, String id2) {
        if (id1 == null || id2 == null) return false;
        return normaliseId(id1).equalsIgnoreCase(normaliseId(id2));
    }

    // ------------------------------------------------------------------
    // Normalisation helpers
    // ------------------------------------------------------------------

    private String normaliseSsn(String ssn) {
        return ssn.replaceAll("[\\s\\-]", "");
    }

    private String normaliseId(String id) {
        return id.trim().replaceAll("\\s+", "");
    }
}
