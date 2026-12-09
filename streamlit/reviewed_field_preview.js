export default function ({ parentElement, data, setTriggerValue }) {
    const preview = parentElement.querySelector(".reviewed-preview");
    const image = preview.querySelector("img");
    const overlay = preview.querySelector(".reviewed-fields");
    image.src = data.image;
    overlay.replaceChildren();
    let selected = data.selected;
    let drag = null;
    const fields = new Map(data.fields.map(field => [field.id, field]));
    const elements = new Map();
    const handle = document.createElement("div");
    handle.className = "reviewed-resize";
    handle.title = "Drag to resize";
    overlay.append(handle);

    function position(field, box) {
        const [left, top, right, bottom] = box;
        const element = elements.get(field.id);
        Object.assign(element.style, {
            left: `${left / 10}%`,
            top: `${top / 10}%`,
            width: `${(right - left) / 10}%`,
            height: `${(bottom - top) / 10}%`,
        });
        if (field.id === selected) {
            handle.style.left = `${right / 10}%`;
            handle.style.top = `${bottom / 10}%`;
        }
    }

    function select(id) {
        elements.get(selected)?.classList.remove("selected");
        selected = id;
        handle.hidden = !fields.has(id);
        if (!handle.hidden) {
            elements.get(id).classList.add("selected");
            position(fields.get(id), fields.get(id).box);
        }
    }

    for (const field of fields.values()) {
        const element = document.createElement("div");
        element.className = "reviewed-box";
        element.title = field.cells ? `${field.label} (${field.cells} character boxes)` : field.label;
        if (field.cells > 1) {
            element.style.backgroundImage = "linear-gradient(to right, #2462d0 1px, transparent 1px)";
            element.style.backgroundSize = `${100 / field.cells}% 100%`;
        }
        element.onpointerdown = event => beginDrag(event, field, false);
        overlay.append(element);
        elements.set(field.id, element);
        position(field, field.box);
    }
    select(selected);
    handle.onpointerdown = event => beginDrag(event, fields.get(selected), true);

    function beginDrag(event, field, resize) {
        if (event.button !== 0 || drag || !field) return;
        event.preventDefault();
        select(field.id);
        drag = { id: event.pointerId, field, resize, x: event.clientX, y: event.clientY, box: field.box };
        overlay.setPointerCapture(event.pointerId);
    }

    const clamp = (value, minimum, maximum) => Math.min(maximum, Math.max(minimum, value));
    overlay.onpointermove = event => {
        if (drag?.id !== event.pointerId) return;
        const bounds = overlay.getBoundingClientRect();
        const dx = (event.clientX - drag.x) * 1000 / bounds.width;
        const dy = (event.clientY - drag.y) * 1000 / bounds.height;
        const [left, top, right, bottom] = drag.field.box;
        const offsetX = clamp(dx, -left, 1000 - right);
        const offsetY = clamp(dy, -top, 1000 - bottom);
        drag.box = drag.resize
            ? [left, top, clamp(right + dx, left + 1, 1000), clamp(bottom + dy, top + 1, 1000)]
            : [left + offsetX, top + offsetY, right + offsetX, bottom + offsetY];
        position(drag.field, drag.box);
    };
    overlay.onpointerup = event => {
        if (drag?.id !== event.pointerId) return;
        const { field, box } = drag;
        drag = null;
        if (field.id !== data.selected || box.some((value, index) => value !== field.box[index])) {
            setTriggerValue("placement", { id: field.id, box });
        }
    };
    overlay.onlostpointercapture = () => {
        if (!drag) return;
        position(drag.field, drag.field.box);
        select(data.selected);
        drag = null;
    };
}
