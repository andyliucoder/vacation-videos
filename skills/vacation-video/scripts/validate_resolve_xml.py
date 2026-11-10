#!/usr/bin/env python3
"""Read-only structural/path checks for FCP7 XML; does not run DaVinci Resolve."""
import argparse
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import url2pathname
import xml.etree.ElementTree as ET


def validate(path):
    tree = ET.parse(path)
    if tree.getroot().tag != 'xmeml':
        raise ValueError('Expected a Final Cut Pro 7 xmeml document')
    definitions = {}
    for f in tree.findall('.//file'):
        value = f.findtext('pathurl')
        if value is None:
            continue
        uri = urlparse(value)
        if uri.scheme != 'file' or uri.netloc not in ('', 'localhost'):
            raise ValueError(f'Expected local media URL: {value}')
        media = Path(url2pathname(uri.path))
        if not media.is_file():
            raise ValueError(f'Media missing: {media}')
        info = (media.resolve(), int(f.findtext('duration')))
        if f.attrib['id'] in definitions and definitions[f.attrib['id']] != info:
            raise ValueError(f'Conflicting definitions for {f.attrib["id"]}')
        definitions[f.attrib['id']] = info
    sequences = tree.findall('.//sequence')
    if not sequences:
        raise ValueError('No sequence found')
    for seq in sequences:
        clips = seq.findall('./media/video/track/clipitem') + seq.findall('./media/audio/track/clipitem')
        ids = [c.attrib['id'] for c in clips]
        if len(ids) != len(set(ids)):
            raise ValueError('Clip item IDs are not unique within the sequence')
        declared = int(seq.findtext('duration'))
        for c in clips:
            cid = c.attrib['id']
            start, end, source_in, source_out = (int(c.findtext(k)) for k in ('start', 'end', 'in', 'out'))
            if min(start, source_in) < 0 or end <= start or source_out <= source_in or end - start != source_out - source_in:
                raise ValueError(f'Invalid or unequal timeline/source interval: {cid}')
            if end > declared:
                raise ValueError(f'Clip extends beyond sequence: {cid}')
            f = c.find('file')
            if f is None or f.attrib['id'] not in definitions:
                raise ValueError(f'Unresolved file definition: {cid}')
            if source_out > definitions[f.attrib['id']][1]:
                raise ValueError(f'Source interval exceeds media duration: {cid}')
            for link in c.findall('link'):
                if link.findtext('linkclipref') not in ids:
                    raise ValueError(f'Unresolved linked clip: {cid}')
        tracks = seq.findall('./media/video/track')
        if not tracks:
            raise ValueError('No primary picture track found')
        cursor = 0
        for c in tracks[0].findall('clipitem'):
            if int(c.findtext('start')) != cursor:
                raise ValueError(f'Gap/overlap on primary picture track at {c.attrib["id"]}')
            cursor = int(c.findtext('end'))
        if cursor != declared:
            raise ValueError('Primary picture length does not match the declared sequence duration')
    return len(sequences), len(definitions)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('xml', type=Path, nargs='+')
    args = p.parse_args()
    for path in args.xml:
        try:
            count, files = validate(path)
        except (ValueError, KeyError, TypeError, ET.ParseError) as error:
            p.error(f'{path}: {error}')
        print(f'{path.name}: OK — {count} sequence(s), {files} media definitions; Resolve import not tested')


if __name__ == '__main__':
    main()
