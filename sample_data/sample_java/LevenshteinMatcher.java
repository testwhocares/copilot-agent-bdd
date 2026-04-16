package com.example.identity.service;

/**
 * LevenshteinMatcher
 *
 * Computes the Levenshtein edit distance between two strings.
 * Used for address and field matching where small typographical errors
 * (insertions, deletions, substitutions) should still allow a match.
 *
 * A lower distance means more similar strings.
 * Default threshold: distance ≤ 3
 */
public class LevenshteinMatcher {

    private static final int DEFAULT_THRESHOLD = 3;

    private final int threshold;

    public LevenshteinMatcher() {
        this.threshold = DEFAULT_THRESHOLD;
    }

    public LevenshteinMatcher(int threshold) {
        this.threshold = threshold;
    }

    /**
     * Compute the Levenshtein edit distance between two strings.
     */
    public int distance(String s1, String s2) {
        if (s1 == null) s1 = "";
        if (s2 == null) s2 = "";

        s1 = s1.trim().toLowerCase();
        s2 = s2.trim().toLowerCase();

        int m = s1.length();
        int n = s2.length();

        int[][] dp = new int[m + 1][n + 1];

        for (int i = 0; i <= m; i++) dp[i][0] = i;
        for (int j = 0; j <= n; j++) dp[0][j] = j;

        for (int i = 1; i <= m; i++) {
            for (int j = 1; j <= n; j++) {
                int cost = (s1.charAt(i - 1) == s2.charAt(j - 1)) ? 0 : 1;
                dp[i][j] = Math.min(
                    Math.min(dp[i - 1][j] + 1, dp[i][j - 1] + 1),
                    dp[i - 1][j - 1] + cost
                );
            }
        }

        return dp[m][n];
    }

    /**
     * Return true if edit distance is within the configured threshold.
     */
    public boolean isMatch(String s1, String s2) {
        return distance(s1, s2) <= threshold;
    }

    /**
     * Normalise distance to a 0–1 similarity score.
     * score = 1 - (distance / max(len(s1), len(s2)))
     */
    public double similarity(String s1, String s2) {
        if (s1 == null || s1.isEmpty()) return s2 == null || s2.isEmpty() ? 1.0 : 0.0;
        int dist = distance(s1, s2);
        int maxLen = Math.max(s1.length(), s2.length());
        return 1.0 - ((double) dist / maxLen);
    }
}
