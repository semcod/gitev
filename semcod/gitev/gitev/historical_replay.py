"""Checkpoint recording and offline replay of observed dashboard projections."""
import argparse
import hashlib
import json
from pathlib import Path
from .live_refactor import Dashboard
from .tui import Tail


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


class Recorder:
    def __init__(self, session):
        self.session = Path(session)
        self.path = self.session / 'replay.jsonl'
        self.view = Dashboard(session)
        self.tail = Tail(self.session / 'events.jsonl')
        self.index = 0
        self.previous = None
        self.path.touch(exist_ok=False)

    def capture(self, stage):
        while True:
            offset = self.tail.offset
            self.tail.poll(self.view)
            if offset == self.tail.offset:
                break
        frame = dict(index=self.index, stage=stage, previous=self.previous,
                     event_offset=self.tail.offset, view=self.view.capture())
        frame['sha256'] = digest(frame)
        with self.path.open('a', encoding='utf8') as stream:
            stream.write(json.dumps(frame, ensure_ascii=True) + '\n')
        self.previous = frame['sha256']
        self.index += 1


def load(path):
    frames = []
    previous = None
    with Path(path).open(encoding='utf8') as stream:
        for line in stream:
            frame = json.loads(line)
            checksum = frame.pop('sha256')
            if frame['index'] != len(frames) or frame['previous'] != previous or digest(frame) != checksum:
                raise ValueError('invalid replay chain')
            frame['sha256'] = checksum
            frames.append(frame)
            previous = checksum
    if not frames:
        raise ValueError('empty replay')
    return frames


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--session', required=True)
    p.add_argument('--frame', type=int)
    a = p.parse_args()
    frames = load(Path(a.session) / 'replay.jsonl')
    if a.frame is not None:
        if not 0 <= a.frame < len(frames): p.error('frame outside timeline')
        print(json.dumps(frames[a.frame], indent=2))
    else:
        print(json.dumps([dict(index=f['index'], stage=f['stage'], sha256=f['sha256']) for f in frames], indent=2))

if __name__ == '__main__': main()
