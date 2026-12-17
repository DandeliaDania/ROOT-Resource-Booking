/** @odoo-module **/

import { registry } from "@web/core/registry";

const MAX_FILE_SIZE = 10 * 1024 * 1024;
const MAX_TOTAL_SIZE = 100 * 1024 * 1024;
const MAX_FILE_COUNT = 20;
const ALLOWED_EXTENSIONS = new Set([".jpg", ".jpeg", ".png", ".webp", ".pdf"]);
const ALLOWED_MIME_TYPES = new Set([
    "image/jpeg",
    "image/png",
    "image/webp",
    "application/pdf",
]);

let stagedFiles = [];

function showError(message) {
    const services = registry.category("services");
    if (services.contains("notification")) {
        const notification = services.get("notification");
        notification.add(message, { title: "Supporting Documents", type: "danger" });
    } else {
        console.error("[ROOM BOOKING] " + message);
    }
}

function validateSelectedFiles(files) {
    const selected = Array.from(files || []);
    if (!selected.length) {
        return true;
    }

    const existingCount = document.querySelectorAll(
        '[data-name="supporting_document_ids"] .o_data_row'
    ).length;
    const newCount = existingCount + stagedFiles.length + selected.length;
    if (newCount > MAX_FILE_COUNT) {
        showError(`A booking can contain at most ${MAX_FILE_COUNT} supporting documents.`);
        return false;
    }

    const stagedSize = stagedFiles.reduce((sum, file) => sum + file.size, 0);
    let selectedSize = 0;
    for (const file of selected) {
        const lowerName = file.name.toLowerCase();
        const dot = lowerName.lastIndexOf(".");
        const extension = dot >= 0 ? lowerName.slice(dot) : "";
        if (!ALLOWED_EXTENSIONS.has(extension)) {
            showError(`"${file.name}" is not allowed. Use JPG, JPEG, PNG, WEBP or PDF.`);
            return false;
        }
        if (file.type && !ALLOWED_MIME_TYPES.has(file.type.toLowerCase())) {
            showError(`"${file.name}" has an unsupported file type.`);
            return false;
        }
        if (file.size <= 0) {
            showError(`"${file.name}" is empty.`);
            return false;
        }
        if (file.size > MAX_FILE_SIZE) {
            showError(`"${file.name}" exceeds the 10 MB individual file limit.`);
            return false;
        }
        selectedSize += file.size;
    }

    if (stagedSize + selectedSize > MAX_TOTAL_SIZE) {
        showError("Supporting documents cannot exceed 100 MB in total.");
        return false;
    }

    stagedFiles = stagedFiles.concat(selected);
    return true;
}

document.addEventListener("change", (event) => {
    const input = event.target;
    if (!(input instanceof HTMLInputElement) || input.type !== "file") {
        if (input.matches && input.matches('[name="resource_id"]')) {
            stagedFiles = [];
        }
        return;
    }

    if (!input.files || !input.files.length) {
        return;
    }

    const supportingSection = input.closest(
        '[data-name="supporting_document_ids"], [name="supporting_document_ids"]'
    );
    if (!supportingSection) {
        return;
    }

    if (!validateSelectedFiles(input.files)) {
        event.stopImmediatePropagation();
        input.value = "";
    }
}, true);
