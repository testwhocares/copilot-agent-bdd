package com.example.identity.service;

/**
 * JaroWinklerMatcher
 *
 * Computes the Jaro-Winkler similarity score between two strings.
 * Used for fuzzy name matching where slight variations (typos, transpositions,
 * abbreviations) should still result in a high similarity score.
 *
 * Score range: 0.0 (completely different) to 1.0 (identical).
 * Default threshold: 0.85
 */
public class JaroWinklerMatcher {

    private static final double DEFAULT_THRESHOLD = 0.85;
    private static final double SCALING_FACTOR = 0.1;
    private static final int MAX_PREFIX_LENGTH = 4;

    private final double threshold;

    public JaroWinklerMatcher() {
        this.threshold = DEFAULT_THRESHOLD;
    }

    public JaroWinklerMatcher(double threshold) {
        this.threshold = threshold;
    }

    /**
     * Compute Jaro-Winkler similarity between two strings.
     * Normalises input: trims, lowercases before comparison.
     */
    public double similarity(String s1, String s2) {
        if (s1 == null || s2 == null) return 0.0;

        s1 = normalise(s1);
        s2 = normalise(s2);

        if (s1.equals(s2)) return 1.0;
        if (s1.isEmpty() || s2.isEmpty()) return 0.0;

        double jaroScore = computeJaro(s1, s2);

        // Winkler prefix bonus
        int prefixLength = commonPrefixLength(s1, s2);
        return jaroScore + (prefixLength * SCALING_FACTOR * (1.0 - jaroScore));
    }

    /**
     * Return true if similarity is at or above the configured threshold.
     */
    public boolean isMatch(String s1, String s2) {
        return similarity(s1, s2) >= threshold;
    }

    // ------------------------------------------------------------------
    // Internal computation
    // ------------------------------------------------------------------

    private double computeJaro(String s1, String s2) {
        int matchWindow = Math.max(s1.length(), s2.length()) / 2 - 1;
        if (matchWindow < 0) matchWindow = 0;

        boolean[] s1Matched = new boolean[s1.length()];
        boolean[] s2Matched = new boolean[s2.length()];

        int matches = 0;
        int transpositions = 0;

        // Count matches
        for (int i = 0; i < s1.length(); i++) {
            int start = Math.max(0, i - matchWindow);
            int end = Math.min(i + matchWindow + 1, s2.length());

            for (int j = start; j < end; j++) {
                if (s2Matched[j] || s1.charAt(i) != s2.charAt(j)) continue;
                s1Matched[i] = true;
                s2Matched[j] = true;
                matches++;
                break;
            }
        }

        if (matches == 0) return 0.0;

        // Count transpositions
        int k = 0;
        for (int i = 0; i < s1.length(); i++) {
            if (!s1Matched[i]) continue;
            while (!s2Matched[k]) k++;
            if (s1.charAt(i) != s2.charAt(k)) transpositions++;
            k++;
        }

        return (
            (double) matches / s1.length() +
            (double) matches / s2.length() +
            (double) (matches - transpositions / 2) / matches
        ) / 3.0;
    }

    private int commonPrefixLength(String s1, String s2) {
        int maxLen = Math.min(MAX_PREFIX_LENGTH, Math.min(s1.length(), s2.length()));
        int prefix = 0;
        for (int i = 0; i < maxLen; i++) {
            if (s1.charAt(i) == s2.charAt(i)) prefix++;
            else break;
        }
        return prefix;
    }

    private String normalise(String s) {
        return s.trim().toLowerCase().replaceAll("\\s+", " ");
    }
}
