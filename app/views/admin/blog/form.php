<!-- ── ADMIN BLOG POST FORM ────────────────────────────────── -->
<div>

  <!-- Header -->
  <div class="mb-5">
    <a href="<?= url('admin/blog') ?>" class="s-link text-sm">
      <i class="fas fa-arrow-left text-xs" aria-hidden="true"></i> Back to posts
    </a>
    <h2 class="s-h3 mt-2 mb-0">
      <?= $post ? 'Edit Post' : 'New Blog Post' ?>
    </h2>
  </div>

  <!-- Self-contained HTML editor (no external API key / license lock) -->
  <style>
    .b-ed-bar{display:flex;flex-wrap:wrap;gap:6px;padding:8px 10px;border:1px solid var(--rule);border-bottom:0;background:rgba(255,255,255,.02)}
    .b-ed-btn{padding:4px 10px;font-size:.78rem;line-height:1.4;border:1px solid var(--rule);background:transparent;color:var(--ink);cursor:pointer}
    .b-ed-btn:hover,.b-ed-btn.is-active{border-color:var(--accent,#e85d04);color:var(--accent,#e85d04)}
    .b-ed-preview{min-height:300px;padding:16px;border:1px solid var(--rule);overflow:auto;line-height:1.7}
    .b-ed-preview h2{font-size:1.35rem;margin:1.25rem 0 .5rem;font-weight:700}
    .b-ed-preview h3{font-size:1.1rem;margin:1rem 0 .4rem;font-weight:600}
    .b-ed-preview p{margin:0 0 .85rem}
    .b-ed-preview ul,.b-ed-preview ol{padding-left:1.3rem;margin:0 0 .85rem}
  </style>

  <form action="<?= url($post ? 'admin/blog/update' : 'admin/blog/store') ?>"
        method="POST" enctype="multipart/form-data">
    <?= Security::csrfField() ?>
    <?php if ($post): ?>
    <input type="hidden" name="id" value="<?= $post['id'] ?>">
    <?php endif; ?>

    <div class="grid grid-cols-1 lg:grid-cols-12 gap-5">

      <!-- ── Main fields ─────────────────────────────────────── -->
      <div class="lg:col-span-8 a-card a-card-pad">
        <div class="a-form-grid">
          <div class="s-field a-span-2">
            <label for="post-title" class="s-label">Post title <span class="s-req">*</span></label>
            <input type="text" name="title" id="post-title" required
                   value="<?= Security::e($post['title'] ?? '') ?>"
                   class="s-input" placeholder="Write a compelling title…">
          </div>

          <div class="s-field a-span-2">
            <label for="excerpt" class="s-label">Excerpt <span class="s-mute">(short summary shown on blog listing)</span></label>
            <textarea id="excerpt" name="excerpt" rows="2" class="s-textarea"
                      placeholder="Brief one-or-two sentence summary of this post…"><?= Security::e($post['excerpt'] ?? '') ?></textarea>
          </div>

          <div class="s-field a-span-2">
            <label for="body" class="s-label">Content <span class="s-req">*</span></label>
            <div class="b-ed-bar" role="toolbar" aria-label="Formatting tools">
              <button type="button" class="b-ed-btn" data-wrap="&lt;h2&gt;|&lt;/h2&gt;">H2</button>
              <button type="button" class="b-ed-btn" data-wrap="&lt;h3&gt;|&lt;/h3&gt;">H3</button>
              <button type="button" class="b-ed-btn" data-wrap="&lt;p&gt;|&lt;/p&gt;">P</button>
              <button type="button" class="b-ed-btn" data-wrap="&lt;strong&gt;|&lt;/strong&gt;">Bold</button>
              <button type="button" class="b-ed-btn" data-wrap="&lt;em&gt;|&lt;/em&gt;">Italic</button>
              <button type="button" class="b-ed-btn" data-wrap="&lt;ul&gt;&#10;  &lt;li&gt;|&lt;/li&gt;&#10;&lt;/ul&gt;">List</button>
              <button type="button" class="b-ed-btn" data-wrap="&lt;a href=&quot;https://&quot; rel=&quot;noopener&quot;&gt;|&lt;/a&gt;">Link</button>
              <button type="button" class="b-ed-btn" data-wrap="&lt;code&gt;|&lt;/code&gt;">Code</button>
              <button type="button" id="bodyPreviewToggle" class="b-ed-btn" style="margin-left:auto">Preview</button>
            </div>
            <textarea name="body" id="body" required
                      class="s-textarea" style="min-height:320px;font-family:ui-monospace,Consolas,monospace;font-size:.88rem"><?= htmlspecialchars($post['body'] ?? '', ENT_QUOTES, 'UTF-8') ?></textarea>
            <div id="bodyPreview" class="b-ed-preview hidden"></div>
          </div>
        </div>

        <p class="s-eyebrow mb-4">SEO settings</p>
        <div class="a-form-grid">
          <div class="s-field a-span-2">
            <label for="meta_title" class="s-label">Meta title <span class="s-mute">(leave blank to use post title)</span></label>
            <input type="text" id="meta_title" name="meta_title" value="<?= Security::e($post['meta_title'] ?? '') ?>"
                   class="s-input" placeholder="Custom SEO Title">
          </div>

          <div class="s-field a-span-2">
            <label for="meta_description" class="s-label">Meta description</label>
            <textarea id="meta_description" name="meta_description" rows="2" class="s-textarea"
                      placeholder="Meta description for search engines…"><?= Security::e($post['meta_description'] ?? '') ?></textarea>
          </div>

          <div class="s-field a-span-2">
            <label for="meta_keywords" class="s-label">Meta keywords</label>
            <input type="text" id="meta_keywords" name="meta_keywords" value="<?= Security::e($post['meta_keywords'] ?? '') ?>"
                   class="s-input" placeholder="keyword1, keyword2, keyword3">
          </div>
        </div>

        <div class="a-form-actions">
          <button type="submit" class="s-btn s-btn--sm">
            <i class="fas fa-save text-xs" aria-hidden="true"></i>
            <?= $post ? 'Update Post' : 'Publish Post' ?>
          </button>
          <a href="<?= url('admin/blog') ?>" class="s-btn--line s-btn--sm">Cancel</a>
        </div>
      </div>

      <!-- ── Side column ─────────────────────────────────────── -->
      <div class="lg:col-span-4 space-y-5">
        <div class="a-card">
          <div class="a-card-head"><h2>Publish settings</h2></div>
          <div class="a-card-pad">
            <div class="s-field">
              <span class="s-label">Publish status</span>
              <label class="s-check" for="is_published">
                <input type="checkbox" name="is_published" id="is_published"
                       <?= ($post['is_published'] ?? 0) ? 'checked' : '' ?>>
                <span class="font-medium" id="publish-label">
                  <?= ($post['is_published'] ?? 0) ? 'Published' : 'Draft' ?>
                </span>
              </label>
            </div>

            <div id="published-at-wrapper" class="s-field" style="margin-bottom:0">
              <label for="published_at" class="s-label">Publish date</label>
              <input type="datetime-local" id="published_at" name="published_at" class="s-input"
                     value="<?= !empty($post['published_at']) ? date('Y-m-d\TH:i', strtotime($post['published_at'])) : date('Y-m-d\TH:i') ?>">
            </div>
          </div>
        </div>

        <div class="a-card">
          <div class="a-card-head"><h2>Featured image</h2></div>
          <div class="a-card-pad">
            <?php if (!empty($post['thumbnail'])): ?>
            <div class="mb-4">
              <img src="<?= uploadUrl($post['thumbnail']) ?>"
                   class="a-preview" style="margin-top:0" alt="Current thumbnail">
              <p class="s-help">Current thumbnail — upload a new one to replace it</p>
            </div>
            <?php endif; ?>

            <label for="thumbnail" class="s-label">Upload image</label>
            <input id="thumbnail" type="file" name="thumbnail" accept="image/*" class="text-sm block w-full" onchange="previewThumb(this)"><img id="thumbPreview" src="" alt="" class="a-preview hidden">
            <p class="s-help">JPEG · PNG · WebP — max 5 MB</p>
          </div>
        </div>

        <div class="a-card">
          <div class="a-card-head"><h2>YouTube video</h2></div>
          <div class="a-card-pad">
            <label for="youtube_url" class="s-label">YouTube video URL</label>
            <input type="url" id="youtube_url" name="youtube_url"
                   value="<?= Security::e($post['youtube_url'] ?? '') ?>"
                   class="s-input" placeholder="https://youtu.be/... or youtube.com/watch?v=...">
            <p class="s-help">Optional — embeds the video player &amp; watch link on this post.</p>
          </div>
        </div>
      </div>
    </div>
  </form>
</div>

<script>
  // Toggle publish-date visibility
  const toggle = document.getElementById('is_published');
  const label  = document.getElementById('publish-label');
  toggle?.addEventListener('change', () => {
    label.textContent = toggle.checked ? 'Published' : 'Draft';
  });

  // Thumbnail preview
  function previewThumb(input) {
    const preview = document.getElementById('thumbPreview');
    if (input.files && input.files[0]) {
      const reader = new FileReader();
      reader.onload = e => {
        preview.src = e.target.result;
        preview.classList.remove('hidden');
      };
      reader.readAsDataURL(input.files[0]);
    }
  }

  // Self-contained HTML editor toolbar & preview toggle
  (function initBodyEditor() {
    const ta = document.getElementById('body');
    const preview = document.getElementById('bodyPreview');
    const toggleBtn = document.getElementById('bodyPreviewToggle');
    if (!ta) return;

    document.querySelectorAll('.b-ed-btn[data-wrap]').forEach(btn => {
      btn.addEventListener('click', () => {
        const [before, after] = btn.dataset.wrap.split('|');
        const start = ta.selectionStart ?? ta.value.length;
        const end = ta.selectionEnd ?? ta.value.length;
        const selected = ta.value.slice(start, end) || 'text';
        ta.value = ta.value.slice(0, start) + before + selected + after + ta.value.slice(end);
        ta.focus();
        ta.setSelectionRange(start + before.length, start + before.length + selected.length);
      });
    });

    toggleBtn?.addEventListener('click', () => {
      const showingPreview = !preview.classList.contains('hidden');
      if (showingPreview) {
        preview.classList.add('hidden');
        ta.classList.remove('hidden');
        toggleBtn.classList.remove('is-active');
        toggleBtn.textContent = 'Preview';
      } else {
        preview.innerHTML = ta.value;
        ta.classList.add('hidden');
        preview.classList.remove('hidden');
        toggleBtn.classList.add('is-active');
        toggleBtn.textContent = 'Edit HTML';
      }
    });
  })();
</script>
