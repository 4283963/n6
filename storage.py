import json
import os
import sys
import tempfile
import csv
from collections import Counter
from typing import List, Dict, Optional, Tuple


def _safe_int(value, default: int = 0) -> int:
    try:
        if value is None or value == "":
            return default
        return int(value)
    except (ValueError, TypeError):
        return default


def _safe_str(value, default: str = "") -> str:
    try:
        if value is None:
            return default
        return str(value)
    except (ValueError, TypeError):
        return default


def _get_app_dir() -> str:
    if getattr(sys, "frozen", False):
        app_dir = os.path.dirname(sys.executable)
    else:
        app_dir = os.path.dirname(os.path.abspath(__file__))
    return app_dir


def _resolve_data_path(filename: str) -> str:
    app_dir = _get_app_dir()
    candidate = os.path.join(app_dir, filename)

    if os.path.isabs(filename):
        return filename

    if os.access(app_dir, os.W_OK):
        return candidate

    temp_dir = os.path.join(tempfile.gettempdir(), "vinyl_manager")
    os.makedirs(temp_dir, exist_ok=True)
    return os.path.join(temp_dir, filename)


class Track:
    def __init__(self, name: str = "", bpm: int = 0, duration: str = ""):
        self.name = _safe_str(name)
        self.bpm = _safe_int(bpm)
        self.duration = _safe_str(duration)

    def to_dict(self) -> Dict:
        return {
            "name": self.name,
            "bpm": int(self.bpm),
            "duration": self.duration
        }

    @classmethod
    def from_dict(cls, data: Dict) -> "Track":
        return cls(
            name=_safe_str(data.get("name", "")),
            bpm=_safe_int(data.get("bpm", 0)),
            duration=_safe_str(data.get("duration", ""))
        )


class Record:
    def __init__(
        self,
        record_id: Optional[str] = None,
        name: str = "",
        artist: str = "",
        release_year: int = 0,
        genre: str = "",
        style_tags: List[str] = None,
        tracks: List[Track] = None,
        notes: str = ""
    ):
        self.id = record_id or self._generate_id()
        self.name = _safe_str(name)
        self.artist = _safe_str(artist)
        self.release_year = _safe_int(release_year)
        self.genre = _safe_str(genre)
        self.style_tags = [_safe_str(t) for t in (style_tags or [])]
        self.tracks = tracks or []
        self.notes = _safe_str(notes)

    def _generate_id(self) -> str:
        import uuid
        return str(uuid.uuid4())

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "name": self.name,
            "artist": self.artist,
            "release_year": int(self.release_year),
            "genre": self.genre,
            "style_tags": list(self.style_tags),
            "tracks": [track.to_dict() for track in self.tracks],
            "notes": self.notes
        }

    @classmethod
    def from_dict(cls, data: Dict) -> "Record":
        tracks_data = data.get("tracks", [])
        if not isinstance(tracks_data, list):
            tracks_data = []
        style_tags = data.get("style_tags", [])
        if not isinstance(style_tags, list):
            style_tags = []
        return cls(
            record_id=_safe_str(data.get("id")),
            name=_safe_str(data.get("name", "")),
            artist=_safe_str(data.get("artist", "")),
            release_year=_safe_int(data.get("release_year", 0)),
            genre=_safe_str(data.get("genre", "")),
            style_tags=[_safe_str(t) for t in style_tags],
            tracks=[Track.from_dict(t) for t in tracks_data],
            notes=_safe_str(data.get("notes", ""))
        )


class Storage:
    def __init__(self, data_file: str = "records.json"):
        self.data_file = _resolve_data_path(data_file)
        self.records: List[Record] = []
        self._load()

    def _load(self) -> None:
        self.records = []
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                records_data = data.get("records", [])
                if not isinstance(records_data, list):
                    records_data = []
                self.records = []
                for r in records_data:
                    if isinstance(r, dict):
                        try:
                            self.records.append(Record.from_dict(r))
                        except Exception:
                            continue
            except (json.JSONDecodeError, IOError, OSError, Exception):
                self.records = []
        else:
            self.records = []

    def _save(self) -> None:
        try:
            data = {
                "records": [r.to_dict() for r in self.records]
            }
            os.makedirs(os.path.dirname(self.data_file), exist_ok=True)
            with open(self.data_file, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except (IOError, OSError, TypeError, ValueError) as e:
            print(f"保存数据失败: {e}")
            raise

    def add_record(self, record: Record) -> str:
        self.records.append(record)
        self._save()
        return record.id

    def update_record(self, record_id: str, record: Record) -> bool:
        for i, r in enumerate(self.records):
            if r.id == record_id:
                record.id = record_id
                self.records[i] = record
                self._save()
                return True
        return False

    def delete_record(self, record_id: str) -> bool:
        for i, r in enumerate(self.records):
            if r.id == record_id:
                del self.records[i]
                self._save()
                return True
        return False

    def get_record(self, record_id: str) -> Optional[Record]:
        for r in self.records:
            if r.id == record_id:
                return r
        return None

    def get_all_records(self) -> List[Record]:
        return list(self.records)

    def search_records(self, keyword: str) -> List[Record]:
        keyword = keyword.lower()
        results = []
        for r in self.records:
            if (keyword in r.name.lower() or
                keyword in r.artist.lower() or
                keyword in r.genre.lower() or
                any(keyword in tag.lower() for tag in r.style_tags) or
                any(keyword in t.name.lower() for t in r.tracks)):
                results.append(r)
        return results

    def filter_by_genre(self, genre: str) -> List[Record]:
        if not genre:
            return self.get_all_records()
        return [r for r in self.records if r.genre.lower() == genre.lower()]

    def filter_by_year(self, year: int) -> List[Record]:
        if year <= 0:
            return self.get_all_records()
        return [r for r in self.records if r.release_year == year]

    def filter_by_bpm_range(self, min_bpm: int, max_bpm: int) -> List[Record]:
        results = []
        for r in self.records:
            for t in r.tracks:
                if min_bpm <= t.bpm <= max_bpm:
                    results.append(r)
                    break
        return results

    def get_all_genres(self) -> List[str]:
        genres = set()
        for r in self.records:
            if r.genre:
                genres.add(r.genre)
        return sorted(list(genres))

    def get_all_style_tags(self) -> List[str]:
        tags = set()
        for r in self.records:
            for tag in r.style_tags:
                if tag:
                    tags.add(tag)
        return sorted(list(tags))

    def get_all_years(self) -> List[int]:
        years = set()
        for r in self.records:
            if r.release_year > 0:
                years.add(r.release_year)
        return sorted(list(years), reverse=True)

    def export_records(self, filepath: str, records: List[Record] = None) -> None:
        try:
            records_to_export = records or self.records
            data = {
                "records": [r.to_dict() for r in records_to_export]
            }
            os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except (IOError, OSError, TypeError, ValueError) as e:
            print(f"导出数据失败: {e}")
            raise

    def import_records(self, filepath: str, merge: bool = True) -> int:
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
            records_data = data.get("records", [])
            if not isinstance(records_data, list):
                records_data = []
            imported_records = []
            for r in records_data:
                if isinstance(r, dict):
                    try:
                        imported_records.append(Record.from_dict(r))
                    except Exception:
                        continue
            if not merge:
                self.records = imported_records
            else:
                existing_ids = {r.id for r in self.records}
                for r in imported_records:
                    if r.id not in existing_ids:
                        self.records.append(r)
            self._save()
            return len(imported_records)
        except (json.JSONDecodeError, IOError, OSError, Exception) as e:
            print(f"导入数据失败: {e}")
            raise

    def get_style_frequency(self, records: List[Record] = None) -> List[Tuple[str, int, float]]:
        records_to_analyze = records or self.records
        total_records = len(records_to_analyze)

        style_counter = Counter()
        genre_counter = Counter()

        for r in records_to_analyze:
            if r.genre:
                genre_counter[r.genre] += 1
            for tag in r.style_tags:
                if tag:
                    style_counter[tag] += 1

        combined = Counter()
        for style, count in style_counter.items():
            combined[style] += count
        for genre, count in genre_counter.items():
            combined[genre] += count

        result = []
        for tag, count in combined.most_common():
            percentage = (count / total_records * 100) if total_records > 0 else 0.0
            result.append((tag, count, round(percentage, 2)))

        return result

    def export_style_report_csv(self, filepath: str, records: List[Record] = None) -> int:
        records_to_analyze = records or self.records
        frequency_data = self.get_style_frequency(records_to_analyze)

        try:
            os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
            with open(filepath, "w", encoding="utf-8-sig", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["风格标签", "出现频次", "占比(%)", "唱片总数"])
                total_records = len(records_to_analyze)
                for tag, count, percentage in frequency_data:
                    writer.writerow([tag, count, percentage, total_records])
            return len(frequency_data)
        except (IOError, OSError, Exception) as e:
            print(f"导出曲风报告失败: {e}")
            raise
