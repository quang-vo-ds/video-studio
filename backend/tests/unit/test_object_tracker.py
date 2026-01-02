"""Unit tests for object tracker."""

import datetime

from video_studio.models import Frame, Object
from video_studio.object_tracker import ObjectTrackerFactory


def test_bytetrack_tracker_basic():
    """Test ByteTrack tracker assigns consistent IDs across frames."""
    tracker = ObjectTrackerFactory.create("bytetrack")()

    # Simulate 3 frames with a person moving slightly
    frames = [
        Frame(
            id="frame_001",
            path="/tmp/frame_001.jpg",
            number=1,
            time=datetime.timedelta(seconds=0),
            objects=[
                Object(
                    label="person",
                    bounding_box=[100, 100, 200, 300],
                    confidence=0.9,
                ),
                Object(
                    label="car",
                    bounding_box=[400, 200, 600, 400],
                    confidence=0.85,
                ),
            ],
        ),
        Frame(
            id="frame_002",
            path="/tmp/frame_002.jpg",
            number=2,
            time=datetime.timedelta(seconds=1),
            objects=[
                Object(
                    label="person",
                    bounding_box=[105, 102, 205, 302],  # Slightly moved
                    confidence=0.88,
                ),
                Object(
                    label="car",
                    bounding_box=[405, 200, 605, 400],  # Slightly moved
                    confidence=0.87,
                ),
            ],
        ),
        Frame(
            id="frame_003",
            path="/tmp/frame_003.jpg",
            number=3,
            time=datetime.timedelta(seconds=2),
            objects=[
                Object(
                    label="person",
                    bounding_box=[110, 105, 210, 305],  # Slightly moved
                    confidence=0.91,
                ),
                Object(
                    label="car",
                    bounding_box=[410, 200, 610, 400],  # Slightly moved
                    confidence=0.86,
                ),
            ],
        ),
    ]

    # Track objects
    tracked_frames = tracker.track(frames)

    # Verify track IDs are assigned
    assert len(tracked_frames) == 3

    for frame in tracked_frames:
        for obj in frame.objects:
            assert obj.track_id is not None, f"Object {obj.label} should have track_id"

    # Verify consistent tracking: same object should have same track_id across frames
    person_track_ids = []
    car_track_ids = []

    for frame in tracked_frames:
        for obj in frame.objects:
            if obj.label == "person":
                person_track_ids.append(obj.track_id)
            elif obj.label == "car":
                car_track_ids.append(obj.track_id)

    # All person detections should have the same track_id
    assert len(set(person_track_ids)) == 1, "Person should have consistent track_id"
    # All car detections should have the same track_id
    assert len(set(car_track_ids)) == 1, "Car should have consistent track_id"
    # Person and car should have different track_ids
    assert person_track_ids[0] != car_track_ids[0], "Different objects should have different track_ids"


def test_bytetrack_tracker_empty_frames():
    """Test ByteTrack tracker handles empty object lists gracefully."""
    tracker = ObjectTrackerFactory.create("bytetrack")()

    frames = [
        Frame(
            id="frame_001",
            path="/tmp/frame_001.jpg",
            number=1,
            objects=[],
        ),
        Frame(
            id="frame_002",
            path="/tmp/frame_002.jpg",
            number=2,
            objects=[
                Object(
                    label="person",
                    bounding_box=[100, 100, 200, 300],
                    confidence=0.9,
                ),
            ],
        ),
    ]

    tracked_frames = tracker.track(frames)

    assert len(tracked_frames) == 2
    assert len(tracked_frames[0].objects) == 0
    assert len(tracked_frames[1].objects) == 1
    # Note: track_id may be None for single detections without prior history
    # ByteTrack needs continuous detections to establish tracks


def test_bytetrack_tracker_reset():
    """Test ByteTrack tracker reset clears state."""
    tracker = ObjectTrackerFactory.create("bytetrack")()

    frames = [
        Frame(
            id="frame_001",
            path="/tmp/frame_001.jpg",
            number=1,
            objects=[
                Object(
                    label="person",
                    bounding_box=[100, 100, 200, 300],
                    confidence=0.9,
                ),
            ],
        ),
    ]

    # First tracking pass
    tracked_frames_1 = tracker.track(frames)
    track_id_1 = tracked_frames_1[0].objects[0].track_id

    # Second tracking pass (reset is called internally)
    tracked_frames_2 = tracker.track(frames)
    track_id_2 = tracked_frames_2[0].objects[0].track_id

    # Track IDs should be consistent since reset is called at start of track()
    assert track_id_1 == track_id_2


if __name__ == "__main__":
    test_bytetrack_tracker_basic()
    test_bytetrack_tracker_empty_frames()
    test_bytetrack_tracker_reset()
    print("All tests passed!")

