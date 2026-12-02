"""Restricted PDF tools called by the model in the separate Colab experiment."""
import json
import math
import pymupdf


class PdfTools:
    def __init__(self, source, answers):
        self.doc = pymupdf.open(stream=source, filetype='pdf')
        if self.doc.needs_pass:
            self.doc.close()
            raise ValueError('Password-protected PDFs are not supported.')
        if not isinstance(answers, dict) or not answers:
            self.doc.close()
            raise ValueError('Answers must be a non-empty dictionary.')
        self.answers = answers
        self.log = []
        self.filled = set()

    def _page(self, page):
        if isinstance(page, bool) or not isinstance(page, int) or not 1 <= page <= len(self.doc):
            raise ValueError('page must be a valid 1-based page number')
        return self.doc[page - 1]

    def _rect(self, page, box):
        if not isinstance(box, list) or len(box) != 4 or any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) for x in box):
            raise ValueError('box must be four finite normalized numbers')
        x0, y0, x1, y1 = box
        if not (0 <= x0 < x1 <= 1000 and 0 <= y0 < y1 <= 1000):
            raise ValueError('box must be ordered and within 0–1000')
        r = self._page(page).rect
        return pymupdf.Rect(r.x0+x0*r.width/1000, r.y0+y0*r.height/1000,
                            r.x0+x1*r.width/1000, r.y0+y1*r.height/1000)

    def _spec(self, key):
        if not isinstance(key, str) or key not in self.answers:
            raise ValueError('answer_key is not present in answers')
        item = self.answers[key]
        if isinstance(item, dict):
            kind, value = item.get('type'), item.get('value')
        elif isinstance(item, bool):
            kind, value = 'checkbox', item
        else:
            kind, value = 'text', item
        if kind not in ('text', 'checkbox', 'option'):
            raise ValueError('unsupported answer type')
        return kind, value

    def inspect_page(self, page: int) -> str:
        """Return selectable text and rectangle geometry in normalized 0-1000 coordinates.

        Args:
            page: One-based PDF page number.
        """
        p = self._page(page)
        bounds = p.rect
        def norm(r):
            return [round((r.x0-bounds.x0)/bounds.width*1000), round((r.y0-bounds.y0)/bounds.height*1000),
                    round((r.x1-bounds.x0)/bounds.width*1000), round((r.y1-bounds.y0)/bounds.height*1000)]
        text = [{'text': line['text'], 'box': norm(pymupdf.Rect(line['bbox']))}
                for block in p.get_text('dict')['blocks'] if 'lines' in block
                for ln in block['lines'] for line in ln['spans'] if line['text'].strip()]
        rectangles = {}
        for drawing in p.get_drawings():
            for item in drawing['items']:
                if item[0] == 're':
                    rect = pymupdf.Rect(item[1])
                    if rect.width >= 4 and rect.height >= 4:
                        b = norm(rect)
                        rectangles[tuple(b)] = b
        return json.dumps({'page': page, 'text': text[:250], 'rectangles': list(rectangles.values())[:400],
                           'note': 'Coordinates are normalized 0–1000 from top-left; lists may be truncated.'}, ensure_ascii=False)

    def write_text(self, page: int, answer_key: str, box: list[float]) -> str:
        """Write an existing text answer in the specified blank rectangle.

        Args:
            page: One-based PDF page number.
            answer_key: Exact key from supplied answers.
            box: Answer area [x0,y0,x1,y1], normalized 0–1000 from top-left.
        """
        kind, value = self._spec(answer_key)
        if kind != 'text' or not isinstance(value, (str, int, float)) or isinstance(value, bool):
            raise ValueError('write_text requires a text answer')
        if answer_key in self.filled:
            raise ValueError('answer has already been placed')
        rect = self._rect(page, box)
        target = self._page(page)
        for size in (10, 9, 8, 7, 6):
            if target.insert_textbox(rect, str(value), fontsize=size, fontname='helv') >= 0:
                self.filled.add(answer_key)
                return 'Text written successfully.'
        raise ValueError('text did not fit; no text was written')

    def mark_checkbox(self, page: int, answer_key: str, box: list[float]) -> str:
        """Mark the checkbox corresponding to the supplied boolean or selected option.

        Args:
            page: One-based PDF page number.
            answer_key: Exact key of an option or checkbox in supplied answers.
            box: Checkbox rectangle [x0,y0,x1,y1], normalized 0–1000 from top-left.
        """
        kind, value = self._spec(answer_key)
        if kind not in ('option', 'checkbox'):
            raise ValueError('mark_checkbox requires an option or checkbox answer')
        if kind == 'checkbox' and not isinstance(value, bool):
            raise ValueError('checkbox values must be boolean')
        if answer_key in self.filled:
            raise ValueError('answer has already been placed')
        rect = self._rect(page, box)
        if rect.width > 30 or rect.height > 30:
            raise ValueError('proposed checkbox is too large')
        if kind == 'option' or value:
            page_obj = self._page(page)
            page_obj.draw_line(rect.tl, rect.br, width=0.8)
            page_obj.draw_line(rect.tr, rect.bl, width=0.8)
        self.filled.add(answer_key)
        return 'Checkbox processed; selected option was marked.' if kind == 'option' or value else 'Checkbox left unmarked for false.'

    def run(self, name, args):
        tools = {'inspect_page': self.inspect_page, 'write_text': self.write_text, 'mark_checkbox': self.mark_checkbox}
        try:
            if name not in tools or not isinstance(args, dict):
                raise ValueError('unknown tool or invalid arguments')
            result = tools[name](**args)
            record = {'tool': name, 'arguments': args, 'ok': True, 'result': result}
        except (ValueError, TypeError, KeyError) as exc:
            record = {'tool': name, 'arguments': args, 'ok': False, 'result': str(exc)}
        self.log.append(record)
        print(json.dumps(record, ensure_ascii=False), flush=True)
        return json.dumps(record, ensure_ascii=False)

    def save(self, path):
        self.doc.save(path, garbage=3, deflate=True)

    def close(self):
        self.doc.close()
