// Colab waits for the approved mapping returned by this editor.
async function editPlacements(mount, pages, suggestions, initial, keys, fixedTypes = {}) {
    const fields = initial.map(field => ({...field, box: [...field.box]}));
    const root = document.createElement('div');
    root.innerHTML = `
        <p>Blue dashed boxes are Qwen suggestions. Red boxes show what will be filled.
        Click an uncovered blue box to use it. Select a red box or use the placement menu.
        Drag the box to move it or drag its lower-right handle to resize it.</p>
        <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center">
            <label>Page <select data-role="page"></select></label>
            <label>Placement <select data-role="placement"></select></label>
            <label>Answer <select data-role="answer"></select></label>
            <label>Type <select data-role="type"></select></label>
            <button type="button" data-role="add">Add box</button>
            <button type="button" data-role="remove">Remove box</button>
            <button type="button" data-role="approve">Approve placements</button>
        </div>
        <p data-role="status" aria-live="polite"></p>
        <svg data-role="preview" viewBox="0 0 1000 1000" preserveAspectRatio="none"
             style="display:block;width:100%;max-width:960px;touch-action:none;background:white">
            <image width="1000" height="1000" preserveAspectRatio="none"></image>
            <g></g>
        </svg>`;
    mount.replaceChildren(root);
    const control = name => root.querySelector(`[data-role="${name}"]`);
    const pageMenu = control('page');
    const placementMenu = control('placement');
    const answerMenu = control('answer');
    const typeMenu = control('type');
    const preview = control('preview');
    const image = preview.querySelector('image');
    const overlay = preview.querySelector('g');
    const types = ['text', 'checkbox', 'option'];
    pages.forEach((_, index) => pageMenu.add(new Option(index + 1, index + 1)));
    keys.forEach(key => answerMenu.add(new Option(key, key)));
    types.forEach(type => typeMenu.add(new Option(type, type)));
    let selected = -1;
    let drag = null;
    const currentPage = () => Number(pageMenu.value);
    const fixedType = key => Object.hasOwn(fixedTypes, key) ? fixedTypes[key] : null;

    function shape(tag, attributes, label) {
        const item = document.createElementNS('http://www.w3.org/2000/svg', tag);
        for (const [key, value] of Object.entries(attributes)) item.setAttribute(key, value);
        if (label) item.textContent = label;
        overlay.append(item);
        return item;
    }

    function draw(field, index) {
        const raw = index === undefined;
        const active = index === selected;
        const color = raw ? '#1458c8' : '#b91c1c';
        const [left, top, right, bottom] = field.box;
        const style = {stroke: color, 'stroke-width': raw ? 4 : active ? 3 : 2,
            'vector-effect': 'non-scaling-stroke'};
        const box = shape('rect', {x: left, y: top, width: right - left, height: bottom - top,
            fill: raw ? 'none' : color, 'fill-opacity': active ? 0.18 : 0.06,
            'stroke-dasharray': raw ? '5 4' : 'none', 'pointer-events': 'all',
            cursor: raw ? 'copy' : 'move', ...style});
        if (raw) {
            box.onclick = () => {
                fields.push({...field, box: [...field.box]});
                selected = fields.length - 1;
                render();
            };
        } else {
            box.onpointerdown = event => beginDrag(event, index, false);
        }
        const title = document.createElementNS('http://www.w3.org/2000/svg', 'title');
        title.textContent = field.key;
        box.append(title);
        shape('text', {x: left, y: Math.max(16, top - (raw ? 19 : 4)), fill: color,
            stroke: 'white', 'stroke-width': 3, 'paint-order': 'stroke', 'font-size': 15,
            'pointer-events': 'none'}, field.key);
        if (active) {
            const handle = shape('rect', {x: right - 10, y: bottom - 10, width: 16, height: 16,
                fill: color, cursor: 'nwse-resize'});
            handle.onpointerdown = event => beginDrag(event, index, true);
        }
    }

    function render() {
        const page = currentPage();
        const source = pages[page - 1];
        preview.style.aspectRatio = source.ratio;
        image.setAttribute('href', source.image);
        overlay.replaceChildren();
        placementMenu.replaceChildren(new Option('Select a box', '-1'));
        suggestions.filter(field => field.page === page).forEach(field => draw(field));
        fields.forEach((field, index) => {
            if (field.page !== page) return;
            placementMenu.add(new Option(field.key, index));
            if (index !== selected) draw(field, index);
        });
        const field = fields[selected];
        if (field) {
            draw(field, selected);
            answerMenu.value = field.key;
            typeMenu.value = field.type;
        }
        placementMenu.value = selected;
        answerMenu.disabled = control('remove').disabled = !field;
        typeMenu.disabled = !field || Boolean(fixedType(field.key));
        const missing = keys.filter(key => !fields.some(field => field.key === key));
        control('status').textContent = missing.length
            ? `No box for ${missing.join(', ')}.`
            : `${fields.length} boxes ready for review.`;
    }

    function point(event) {
        const bounds = preview.getBoundingClientRect();
        return [(event.clientX - bounds.left) * 1000 / bounds.width,
                (event.clientY - bounds.top) * 1000 / bounds.height];
    }

    function beginDrag(event, index, resize) {
        if (event.button !== 0 || drag) return;
        event.preventDefault();
        selected = index;
        drag = {id: event.pointerId, resize, start: point(event), box: [...fields[index].box]};
        preview.setPointerCapture(event.pointerId);
        render();
    }

    const clamp = (value, minimum, maximum) => Math.min(maximum, Math.max(minimum, value));
    preview.onpointermove = event => {
        if (!drag || drag.id !== event.pointerId) return;
        const [x, y] = point(event);
        const [left, top, right, bottom] = drag.box;
        const dx = x - drag.start[0];
        const dy = y - drag.start[1];
        const moveX = clamp(dx, -left, 1000 - right);
        const moveY = clamp(dy, -top, 1000 - bottom);
        fields[selected].box = drag.resize
            ? [left, top, clamp(right + dx, left + 1, 1000), clamp(bottom + dy, top + 1, 1000)]
            : [left + moveX, top + moveY, right + moveX, bottom + moveY];
        render();
    };
    preview.onlostpointercapture = () => { drag = null; };
    pageMenu.onchange = () => { selected = -1; render(); };
    placementMenu.onchange = () => { selected = Number(placementMenu.value); render(); };
    answerMenu.onchange = () => {
        const field = fields[selected];
        field.key = answerMenu.value;
        field.type = fixedType(field.key) || field.type;
        render();
    };
    typeMenu.onchange = () => { fields[selected].type = typeMenu.value; render(); };
    control('add').onclick = () => {
        const key = keys.find(name => !fields.some(field => field.key === name)) || keys[0];
        fields.push({key, page: currentPage(), type: fixedType(key) || 'text', box: [400, 440, 600, 475]});
        selected = fields.length - 1;
        render();
    };
    control('remove').onclick = () => { fields.splice(selected, 1); selected = -1; render(); };
    render();

    return new Promise(resolve => {
        control('approve').onclick = () => {
            control('status').textContent = `${fields.length} placements approved. Fill the PDF to apply them.`;
            root.querySelectorAll('select, button').forEach(input => { input.disabled = true; });
            preview.style.pointerEvents = 'none';
            resolve(fields);
        };
    });
}
