export function el(tag, text, className) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
}

export function marked(node, text) {
    for (const part of text.split(/(<u>[^<>]*<\/u>)/g)) {
        node.append(part.startsWith('<u>') ? el('u', part.slice(3, -4)) : part);
    }
    return node;
}

export function content(text) {
    const box = el('div', undefined, 'prompt');
    box.lang = 'en';
    for (const paragraph of text.split(/\n\n+/)) box.append(marked(el('p'), paragraph));
    return box;
}

export function inputGroup(f, index) {
    const fieldset = el('fieldset');
    const multi = f.answer?.length > 1;
    fieldset.append(el('legend', f.label || (multi ? '选择 ' + f.answer.length + ' 项' : '选择一项')));
    const inputs = [];
    if (f.text) {
        const input = el('input', undefined, 'text-entry');
        input.type = 'text';
        input.autocapitalize = 'none';
        input.spellcheck = false;
        input.autocomplete = 'off';
        input.setAttribute('aria-label', f.label);
        fieldset.append(input);
        inputs.push(input);
    } else {
        f.choices.forEach((choice, i) => {
            const label = el('label', undefined, 'option-btn');
            const input = el('input');
            input.type = multi ? 'checkbox' : 'radio';
            input.name = 'field-' + index;
            input.value = String(i + 1);
            const text = marked(el('span', undefined, 'option-text'), (i + 1) + '. ' + choice);
            text.lang = 'en';
            label.append(input, text);
            inputs.push(input);
            fieldset.append(label);
        });
    }
    return {f, fieldset, inputs};
}

export function selection(group) {
    if (group.f.text) return group.inputs[0].value.trim().toLowerCase();
    return group.inputs.filter(input => input.checked).map(input => Number(input.value));
}

export function limitChoices(group) {
    if (group.f.answer?.length > 1) {
        const full = selection(group).length >= group.f.answer.length;
        for (const input of group.inputs) input.disabled = full && !input.checked;
    }
}

export function isAnswered(field, value) {
    return field.text ? typeof value === 'string' && value.trim().length > 0
        : Array.isArray(value) && value.length === field.answer.length;
}

export function responseIsCorrect(field, value) {
    if (!isAnswered(field, value)) return false;
    if (field.text) return value.trim().toLowerCase() === field.text.toLowerCase();
    return [field.answer, ...(field.alternatives || [])].some(key =>
        key.length === value.length && key.every(n => value.includes(n)));
}
