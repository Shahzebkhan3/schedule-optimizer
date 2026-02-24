"""Tests for the distance module."""

import pytest
from schedule_optimizer.distance import haversine


class TestHaversine:
    """Test the Haversine distance calculation."""

    def test_same_point(self):
        """Distance from a point to itself should be zero."""
        assert haversine(37.4979, 127.0276, 37.4979, 127.0276) == pytest.approx(0.0)

    def test_gangnam_to_jongno(self):
        """Test known distance between Gangnam-gu and Jongno-gu."""
        # Relative_1 (Gangnam) to Relative_8 (Jongno)
        dist = haversine(37.4979, 127.0276, 37.5800, 126.9844)
        # Approximate straight-line distance ~9.7 km
        assert 8.0 < dist < 12.0

    def test_nearby_gangnam_locations(self):
        """Two locations in Gangnam should be close together."""
        # Relative_1 to Relative_3 (both Gangnam-gu)
        dist = haversine(37.4979, 127.0276, 37.5172, 127.0286)
        assert dist < 3.0  # Should be under 3 km

    def test_gangnam_to_songpa(self):
        """Test distance from Gangnam to Songpa."""
        # Relative_1 (Gangnam) to Relative_10 (Songpa)
        dist = haversine(37.4979, 127.0276, 37.5133, 127.1028)
        assert 5.0 < dist < 10.0

    def test_symmetry(self):
        """Distance A->B should equal B->A."""
        d1 = haversine(37.4979, 127.0276, 37.5800, 126.9844)
        d2 = haversine(37.5800, 126.9844, 37.4979, 127.0276)
        assert d1 == pytest.approx(d2)

    def test_positive_distance(self):
        """Distance between different points should always be positive."""
        dist = haversine(37.4979, 127.0276, 37.5340, 127.0026)
        assert dist > 0
