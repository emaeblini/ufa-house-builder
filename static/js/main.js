const menuButton = document.querySelector('[data-menu-toggle]');
const navigation = document.querySelector('.main-nav');

if (menuButton) {
    menuButton.addEventListener('click', () => {
        const opened = navigation.classList.toggle('open');
        menuButton.setAttribute('aria-expanded', String(opened));
    });
}

const modal = document.getElementById('callback-modal');
const houseInput = document.getElementById('callback-house-id');
const modalTitle = document.getElementById('modal-title');
const closeButton = document.querySelector('[data-close-callback]');

function closeModal() {
    modal.hidden = true;
    document.body.classList.remove('modal-open');
}

document.querySelectorAll('[data-open-callback]').forEach(button => {
    button.addEventListener('click', () => {
        houseInput.value = button.dataset.houseId || '';
        modalTitle.textContent = button.dataset.callbackTitle || (button.dataset.houseId ? 'Уточнить стоимость' : 'Заказать звонок');
        modal.hidden = false;
        document.body.classList.add('modal-open');
        modal.querySelector('input[name="name"]').focus();
    });
});

closeButton.addEventListener('click', closeModal);
modal.addEventListener('click', event => {
    if (event.target === modal) closeModal();
});
document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && !modal.hidden) closeModal();
});

const callbackForm = document.getElementById('callback-form');
const nameInput = callbackForm.elements.name;
const phoneInput = callbackForm.elements.phone;
const agreementInput = callbackForm.elements.agreement;
const submitButton = callbackForm.querySelector('button[type="submit"]');
const generalError = document.getElementById('callback-form-error');
const nameError = 'Введите имя: не менее двух букв, допустимы пробелы и дефисы.';
const phoneError = 'Введите полный номер в формате +7 (912) 123-45-67.';
const agreementError = 'Подтвердите согласие на обработку данных.';
let sending = false;

function maskPhone(value) {
    if (!value) return '';
    if (!/^\+?[0-9() -]*$/.test(value)) return value;
    let digits = value.replace(/[^0-9]/g, '');
    if (value.startsWith('+')) {
        if (!digits) return '+';
        if (!digits.startsWith('7')) return value;
        digits = digits.slice(1);
    } else if (digits.length !== 10 && /^[78]/.test(digits)) {
        digits = digits.slice(1);
    }
    if (digits.length > 10) return value;
    let result = '+7';
    if (digits.length) result += ' (' + digits.slice(0, 3);
    if (digits.length >= 3) result += ')';
    if (digits.length > 3) result += ' ' + digits.slice(3, 6);
    if (digits.length > 6) result += '-' + digits.slice(6, 8);
    if (digits.length > 8) result += '-' + digits.slice(8);
    return result;
}

function isValidName(value) {
    value = value.replace(/^ +| +$/g, '');
    return value.length <= 100 && /^\p{L}[\p{L} -]*\p{L}$/u.test(value);
}

function isValidPhone(value) {
    return /^\+7 \([3489][0-9]{2}\) [0-9]{3}-[0-9]{2}-[0-9]{2}$/.test(value);
}

function showError(field, message) {
    document.getElementById(field + '-error').textContent = message || '';
    callbackForm.elements[field].setAttribute('aria-invalid', String(Boolean(message)));
}

function validForm() {
    return isValidName(nameInput.value) && isValidPhone(phoneInput.value) && agreementInput.checked;
}

function updateSubmit() {
    submitButton.disabled = sending || !validForm();
}

nameInput.addEventListener('input', () => {
    showError('name', isValidName(nameInput.value) ? '' : nameError);
    updateSubmit();
});
phoneInput.addEventListener('input', event => {
    const digitsAfterCursor = phoneInput.value.slice(phoneInput.selectionStart).replace(/[^0-9]/g, '').length;
    if (event.inputType === 'deleteContentBackward' &&
        /\+7 \([0-9]{3}$/.test(phoneInput.value) &&
        phoneInput.selectionStart === phoneInput.value.length) {
        phoneInput.value = phoneInput.value.slice(0, -1);
    }
    phoneInput.value = maskPhone(phoneInput.value);
    if (digitsAfterCursor > 0) {
        let position = phoneInput.value.length;
        let remaining = digitsAfterCursor;
        while (position > 0 && remaining > 0) {
            position--;
            if (/[0-9]/.test(phoneInput.value[position])) remaining--;
        }
        phoneInput.setSelectionRange(position, position);
    }
    showError('phone', isValidPhone(phoneInput.value) ? '' : phoneError);
    updateSubmit();
});
agreementInput.addEventListener('change', () => {
    showError('agreement', agreementInput.checked ? '' : agreementError);
    updateSubmit();
});
if (phoneInput.value) phoneInput.value = maskPhone(phoneInput.value);
updateSubmit();

callbackForm.addEventListener('submit', async event => {
    event.preventDefault();
    if (sending) return;
    if (!validForm()) {
        showError('name', isValidName(nameInput.value) ? '' : nameError);
        showError('phone', isValidPhone(phoneInput.value) ? '' : phoneError);
        showError('agreement', agreementInput.checked ? '' : agreementError);
        return;
    }
    sending = true;
    updateSubmit();
    generalError.hidden = true;
    try {
        const response = await fetch(callbackForm.action, {
            method: 'POST',
            body: new FormData(callbackForm),
            headers: {Accept: 'application/json'}
        });
        const result = await response.json();
        if (response.ok && result.redirect) {
            window.location.assign(result.redirect);
            return;
        }
        if (result.errors) {
            for (const field of ['name', 'phone', 'agreement']) {
                showError(field, result.errors[field]);
            }
            if (result.errors.form) throw new Error(result.errors.form);
        } else {
            throw new Error('Не удалось отправить заявку. Попробуйте ещё раз.');
        }
    } catch (error) {
        generalError.textContent = error instanceof SyntaxError || error instanceof TypeError
            ? 'Не удалось отправить заявку. Проверьте соединение и попробуйте ещё раз.'
            : error.message;
        generalError.hidden = false;
    } finally {
        sending = false;
        updateSubmit();
    }
});

const gallery = document.querySelector('[data-gallery]');
if (gallery) {
    const mainPhoto = gallery.querySelector('[data-gallery-main]');
    const photos = gallery.querySelectorAll('[data-gallery-photo]');
    let current = 0;
    function selectPhoto(index) {
        current = (index + photos.length) % photos.length;
        mainPhoto.hidden = false;
        mainPhoto.nextElementSibling.hidden = true;
        mainPhoto.src = photos[current].dataset.galleryPhoto;
        photos.forEach((photo, i) => photo.setAttribute('aria-pressed', String(i === current)));
    }
    photos.forEach((photo, index) => photo.addEventListener('click', () => selectPhoto(index)));
    if (photos.length > 1) {
        gallery.querySelector('[data-gallery-prev]').addEventListener('click', () => selectPhoto(current - 1));
        gallery.querySelector('[data-gallery-next]').addEventListener('click', () => selectPhoto(current + 1));
    }
}

async function postAdminForm(form) {
    const response = await fetch(form.getAttribute('action'), {
        method: 'POST',
        body: new FormData(form),
        headers: {Accept: 'application/json'}
    });
    if (!response.ok) throw new Error();
    return response.json();
}

const confirmDialog = document.getElementById('confirm-dialog');

if (confirmDialog) {
    const title = document.getElementById('confirm-title');
    const confirmButton = document.getElementById('confirm-action');
    const cancelButton = document.getElementById('cancel-action');
    const error = document.getElementById('confirm-error');
    let selectedForm = null;

    document.querySelectorAll('form[data-confirm]').forEach(form => {
        form.addEventListener('submit', event => {
            event.preventDefault();
            selectedForm = form;
            const label = form.dataset.confirm;
            title.textContent = 'Вы действительно хотите ' + label.toLowerCase() + '?';
            confirmButton.textContent = label;
            error.hidden = true;
            confirmDialog.showModal();
        });
    });

    cancelButton.addEventListener('click', () => confirmDialog.close());
    confirmDialog.addEventListener('cancel', event => {
        if (confirmButton.disabled) event.preventDefault();
    });

    confirmButton.addEventListener('click', async () => {
        if (!selectedForm || confirmButton.disabled) return;
        confirmButton.disabled = true;
        cancelButton.disabled = true;
        error.hidden = true;
        const deleting = !selectedForm.classList.contains('close-request');

        try {
            const result = await postAdminForm(selectedForm);
            const row = selectedForm.closest('tr');

            if (deleting) {
                if (!result.deleted) throw new Error();
                const scrollY = window.scrollY;
                const table = row.closest('.table-scroll');
                const scrollLeft = table.scrollLeft;
                const body = row.parentElement;
                confirmDialog.close();
                row.remove();
                if (body.rows.length === 1) {
                    body.querySelector('[data-empty-row]').hidden = false;
                }
                if (selectedForm.classList.contains('delete-house')) {
                    document.getElementById('house-count').textContent = result.house_count;
                } else {
                    document.getElementById('request-count').textContent = result.request_count;
                    document.getElementById('open-request-count').textContent = result.new_count;
                }
                table.scrollLeft = scrollLeft;
                window.scrollTo({top: scrollY, behavior: 'instant'});
            } else {
                if (!result.processed) throw new Error();
                row.style.height = row.getBoundingClientRect().height + 'px';
                row.querySelector('[data-request-status]').textContent = 'Закрыта';
                document.getElementById('open-request-count').textContent = result.new_count;
                confirmDialog.close();
                selectedForm.hidden = true;
            }
            selectedForm = null;
        } catch {
            error.textContent = 'Не удалось ' + selectedForm.dataset.confirm.toLowerCase() + '. Попробуйте ещё раз.';
            error.hidden = false;
        } finally {
            confirmButton.disabled = false;
            cancelButton.disabled = false;
        }
    });
}

document.querySelectorAll('.comment-edit').forEach(editor => {
    const display = editor.querySelector('.comment-display');
    const pencil = editor.querySelector('.comment-pencil');
    const text = editor.querySelector('.comment-text');
    const form = editor.querySelector('.request-form');
    const textarea = form.querySelector('textarea');
    const save = form.querySelector('button[type="submit"]');
    const cancel = form.querySelector('[data-cancel-comment]');
    const error = form.querySelector('.field-error');

    function closeEditor() {
        textarea.value = textarea.defaultValue;
        error.hidden = true;
        form.hidden = true;
        display.hidden = false;
        editor.classList.remove('editing');
        pencil.focus({preventScroll: true});
    }

    pencil.addEventListener('click', () => {
        display.hidden = true;
        form.hidden = false;
        editor.classList.add('editing');
        textarea.focus({preventScroll: true});
    });

    cancel.addEventListener('click', closeEditor);

    form.addEventListener('submit', async event => {
        event.preventDefault();
        if (save.disabled) return;
        save.disabled = true;
        cancel.disabled = true;
        textarea.readOnly = true;
        error.hidden = true;

        try {
            const result = await postAdminForm(form);
            if (typeof result.manager_comment !== 'string') throw new Error();

            const row = editor.closest('tr');
            const scrollY = window.scrollY;
            const table = editor.closest('.table-scroll');
            const scrollLeft = table.scrollLeft;
            row.style.height = row.getBoundingClientRect().height + 'px';
            text.textContent = result.manager_comment || 'Добавить комментарий';
            text.classList.toggle('empty-comment', !result.manager_comment);
            textarea.defaultValue = result.manager_comment;
            closeEditor();
            table.scrollLeft = scrollLeft;
            if (window.scrollY !== scrollY) window.scrollTo({top: scrollY, behavior: 'instant'});
        } catch {
            error.textContent = 'Не удалось сохранить комментарий. Попробуйте ещё раз.';
            error.hidden = false;
        } finally {
            save.disabled = false;
            cancel.disabled = false;
            textarea.readOnly = false;
        }
    });
});
