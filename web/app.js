const documentGrid = document.querySelector('#documentGrid');
const emptyState = document.querySelector('#emptyState');
const documentCount = document.querySelector('#documentCount');
const searchInput = document.querySelector('#searchInput');
const tagFilter = document.querySelector('#tagFilter');
const uploadDialog = document.querySelector('#uploadDialog');
const uploadForm = document.querySelector('#uploadForm');
const fileInput = document.querySelector('#fileInput');
const fileLabel = document.querySelector('#fileLabel');
const formMessage = document.querySelector('#formMessage');
const documentTemplate = document.querySelector('#documentTemplate');

let documents = [];

const formatSize = (bytes) => bytes < 1024 * 1024
  ? `${Math.max(1, Math.round(bytes / 1024))} KB`
  : `${(bytes / (1024 * 1024)).toFixed(1)} MB`;

const formatDate = (value) => new Intl.DateTimeFormat('en', { month: 'short', day: 'numeric', year: 'numeric' }).format(new Date(value));

function fileType(document) {
  if (document.contentType === 'application/pdf') return 'PDF';
  if (document.contentType?.startsWith('image/')) return 'IMG';
  return 'TXT';
}

function visibleDocuments() {
  const phrase = searchInput.value.trim().toLowerCase();
  return documents.filter((document) => {
    const matchesSearch = !phrase || `${document.title} ${document.fileName} ${document.tag}`.toLowerCase().includes(phrase);
    return matchesSearch && (!tagFilter.value || document.tag === tagFilter.value);
  });
}

function renderTags() {
  const selectedTag = tagFilter.value;
  const tags = [...new Set(documents.map((document) => document.tag))].sort();
  tagFilter.innerHTML = '<option value="">All categories</option>';
  tags.forEach((tag) => tagFilter.add(new Option(tag, tag)));
  tagFilter.value = tags.includes(selectedTag) ? selectedTag : '';
}

function renderDocuments() {
  const shown = visibleDocuments();
  documentGrid.innerHTML = '';
  emptyState.hidden = shown.length !== 0;
  documentGrid.hidden = shown.length === 0;
  documentCount.textContent = `${shown.length} ${shown.length === 1 ? 'document' : 'documents'}`;

  shown.forEach((item) => {
    const fragment = documentTemplate.content.cloneNode(true);
    fragment.querySelector('.file-mark').textContent = fileType(item);
    fragment.querySelector('.tag').textContent = item.tag;
    fragment.querySelector('h2').textContent = item.title;
    fragment.querySelector('.details').textContent = `${formatSize(item.size)} · Added ${formatDate(item.uploadedAt)}`;
    fragment.querySelector('.open-link').href = `/api/documents/${item.id}/download`;
    fragment.querySelector('.delete-button').addEventListener('click', () => removeDocument(item));
    documentGrid.append(fragment);
  });
}

async function loadDocuments() {
  const reply = await fetch('/api/documents');
  if (!reply.ok) throw new Error('Could not load documents');
  documents = await reply.json();
  renderTags();
  renderDocuments();
}

async function removeDocument(document) {
  if (!confirm(`Remove “${document.title}”?`)) return;
  const reply = await fetch(`/api/documents/${document.id}`, { method: 'DELETE' });
  if (!reply.ok) return alert('Could not remove this document. Please try again.');
  documents = documents.filter((item) => item.id !== document.id);
  renderTags();
  renderDocuments();
}

function openUpload() {
  uploadForm.reset();
  fileLabel.textContent = 'Choose a file or drop it here';
  formMessage.textContent = '';
  uploadDialog.showModal();
}

document.querySelector('#openUpload').addEventListener('click', openUpload);
document.querySelector('#emptyUpload').addEventListener('click', openUpload);
document.querySelector('#closeUpload').addEventListener('click', () => uploadDialog.close());
searchInput.addEventListener('input', renderDocuments);
tagFilter.addEventListener('change', renderDocuments);
fileInput.addEventListener('change', () => { fileLabel.textContent = fileInput.files[0]?.name || 'Choose a file or drop it here'; });

uploadForm.addEventListener('submit', async (event) => {
  event.preventDefault();
  const submitButton = document.querySelector('#submitUpload');
  submitButton.disabled = true;
  formMessage.textContent = 'Uploading…';
  try {
    const reply = await fetch('/api/documents', { method: 'POST', body: new FormData(uploadForm) });
    const result = await reply.json();
    if (!reply.ok) throw new Error(result.error || 'Upload failed');
    documents.unshift(result);
    renderTags();
    renderDocuments();
    uploadDialog.close();
  } catch (error) {
    formMessage.textContent = error.message;
  } finally {
    submitButton.disabled = false;
  }
});

loadDocuments().catch(() => {
  emptyState.hidden = false;
  documentGrid.hidden = true;
  documentCount.textContent = 'Could not connect to the document service';
});
