function resizeTextarea(textarea) {
    textarea.style.height = "auto";
    textarea.style.height = `${textarea.scrollHeight}px`;
}

document.addEventListener("DOMContentLoaded", () => {
    const textareas = document.querySelectorAll("textarea");
    textareas.forEach(resizeTextarea);
    textareas.forEach((textarea) => {
        textarea.addEventListener("input", () => resizeTextarea(textarea));
    });
});
