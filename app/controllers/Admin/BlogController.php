<?php
namespace Admin;

require_once ROOT_PATH . '/app/controllers/BaseController.php';

class BlogController extends \BaseController {

    // ── List all posts ────────────────────────────────────────
    public function index(): void {
        requireAdmin();
        $posts = $this->db->query(
            "SELECT bp.*, u.name AS author_name
             FROM blog_posts bp
             JOIN users u ON u.id = bp.user_id
             ORDER BY bp.created_at DESC"
        )->fetchAll();

        $this->view('admin.blog.index', [
            'layout'    => 'admin',
            'pageTitle' => 'Blog Posts — Admin',
            'posts'     => $posts,
        ]);
    }

    // ── Show add form ─────────────────────────────────────────
    public function add(): void {
        requireAdmin();
        $this->view('admin.blog.form', [
            'layout'    => 'admin',
            'pageTitle' => 'Add Blog Post — Admin',
            'post'      => null,
        ]);
    }

    // ── Store new post ────────────────────────────────────────
    public function store(): void {
        requireAdmin();
        if ($_SERVER['REQUEST_METHOD'] !== 'POST') redirect(url('admin/blog'));
        $this->validateCsrf();

        $data  = $this->extractFormData();
        $thumb = $this->handleImageUpload('thumbnail', 'blog');
        $slug  = $this->uniqueSlug($data['slug'] ?: 'post');
        $cols  = $this->blogColumns();

        $fields = [
            'user_id'      => (int) $_SESSION['admin_id'],
            'title'        => $data['title'],
            'slug'         => $slug,
            'excerpt'      => $data['excerpt'],
            'body'         => $data['body'],
            'thumbnail'    => $thumb,
            'is_published' => $data['is_published'],
            'published_at' => $data['published_at'],
        ];
        foreach (['meta_title', 'meta_description', 'meta_keywords'] as $metaCol) {
            if (in_array($metaCol, $cols, true)) {
                $fields[$metaCol] = $data[$metaCol];
            }
        }
        if (in_array('youtube_url', $cols, true)) {
            $fields['youtube_url'] = $data['youtube_url'];
        } elseif (!empty($data['youtube_url']) && extractYoutubeId($fields['body']) === null) {
            $fields['body'] = youtubeSectionHtml($data['youtube_url'], $data['title']) . "\n" . $fields['body'];
        }

        $colList = implode(', ', array_map(static fn($c) => "`{$c}`", array_keys($fields)));
        $holders = implode(', ', array_fill(0, count($fields), '?'));
        $this->db->prepare("INSERT INTO blog_posts ({$colList}) VALUES ({$holders})")
            ->execute(array_values($fields));

        setFlash('success', 'Blog post created successfully.');
        redirect(url('admin/blog'));
    }

    // ── Show edit form ────────────────────────────────────────
    public function edit(): void {
        requireAdmin();
        $id   = (int)($_GET['id'] ?? 0);
        $post = $this->findPost($id);
        $this->view('admin.blog.form', [
            'layout'    => 'admin',
            'pageTitle' => 'Edit Post — Admin',
            'post'      => $post,
        ]);
    }

    // ── Update post ───────────────────────────────────────────
    public function update(): void {
        requireAdmin();
        if ($_SERVER['REQUEST_METHOD'] !== 'POST') redirect(url('admin/blog'));
        $this->validateCsrf();

        $id    = (int)($_POST['id'] ?? 0);
        $post  = $this->findPost($id);
        $data  = $this->extractFormData();
        $thumb = $this->handleImageUpload('thumbnail', 'blog') ?? $post['thumbnail'];
        $slug  = $this->uniqueSlug($data['slug'] ?: 'post', $id);
        $cols  = $this->blogColumns();

        $fields = [
            'title'        => $data['title'],
            'slug'         => $slug,
            'excerpt'      => $data['excerpt'],
            'body'         => $data['body'],
            'thumbnail'    => $thumb,
            'is_published' => $data['is_published'],
            'published_at' => $data['published_at'],
        ];
        foreach (['meta_title', 'meta_description', 'meta_keywords'] as $metaCol) {
            if (in_array($metaCol, $cols, true)) {
                $fields[$metaCol] = $data[$metaCol];
            }
        }
        if (in_array('youtube_url', $cols, true)) {
            $fields['youtube_url'] = $data['youtube_url'];
        } elseif (!empty($data['youtube_url']) && extractYoutubeId($fields['body']) === null) {
            $fields['body'] = youtubeSectionHtml($data['youtube_url'], $data['title']) . "\n" . $fields['body'];
        }

        $assigns = implode(', ', array_map(static fn($c) => "`{$c}` = ?", array_keys($fields)));
        $values  = array_values($fields);
        $values[] = $id;
        $this->db->prepare("UPDATE blog_posts SET {$assigns} WHERE id = ?")->execute($values);

        setFlash('success', 'Blog post updated successfully.');
        redirect(url('admin/blog'));
    }

    // ── Delete post ───────────────────────────────────────────
    public function delete(): void {
        requireAdmin();
        if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
            redirect(url('admin/blog'));
        }
        $this->validateCsrf();
        $id = (int)($_POST['id'] ?? 0);
        $this->db->prepare("DELETE FROM blog_posts WHERE id = ?")->execute([$id]);
        setFlash('success', 'Blog post deleted.');
        redirect(url('admin/blog'));
    }

    // ── Private helpers ───────────────────────────────────────

    private function findPost(int $id): array {
        $stmt = $this->db->prepare("SELECT * FROM blog_posts WHERE id = ?");
        $stmt->execute([$id]);
        $row = $stmt->fetch();
        if (!$row) {
            setFlash('error', 'Post not found.');
            redirect(url('admin/blog'));
        }
        return $row;
    }

    private function extractFormData(): array {
        $s = fn($k) => \Security::sanitize($_POST[$k] ?? '');
        $isPublished = isset($_POST['is_published']) ? 1 : 0;
        $publishedAt = $isPublished
            ? (trim($_POST['published_at'] ?? '') ?: date('Y-m-d H:i:s'))
            : null;

        return [
            'title'            => $s('title'),
            'slug'             => slugify($s('title')),
            'excerpt'          => $s('excerpt'),
            'body'             => trim($_POST['body'] ?? ''),   // Allow HTML from editor
            'is_published'     => $isPublished,
            'published_at'     => $publishedAt,
            'meta_title'       => $s('meta_title'),
            'meta_description' => $s('meta_description'),
            'meta_keywords'    => $s('meta_keywords'),
            'youtube_url'      => normalizeYoutubeUrl($_POST['youtube_url'] ?? ''),
        ];
    }

    private function handleImageUpload(string $field, string $subDir): ?string {
        if (isset($_FILES[$field]) && $_FILES[$field]['error'] === UPLOAD_ERR_OK) {
            try {
                return \Security::uploadImage($_FILES[$field], $subDir);
            } catch (\RuntimeException $e) {
                setFlash('warning', 'Image upload skipped: ' . $e->getMessage());
            }
        }
        return null;
    }

    /**
     * Return existing columns of `blog_posts`, adding missing SEO meta columns if permitted.
     *
     * @return string[]
     */
    private function blogColumns(): array {
        $cols = array_map(
            static fn($r) => (string) $r['Field'],
            $this->db->query("SHOW COLUMNS FROM `blog_posts`")->fetchAll()
        );
        $needed = [
            'youtube_url'      => "ADD COLUMN `youtube_url` VARCHAR(255) DEFAULT NULL AFTER `thumbnail`",
            'meta_title'       => "ADD COLUMN `meta_title` VARCHAR(255) DEFAULT NULL AFTER `published_at`",
            'meta_description' => "ADD COLUMN `meta_description` VARCHAR(320) DEFAULT NULL AFTER `meta_title`",
            'meta_keywords'    => "ADD COLUMN `meta_keywords` VARCHAR(255) DEFAULT NULL AFTER `meta_description`",
        ];
        $missing = array_diff(array_keys($needed), $cols);
        if ($missing) {
            try {
                $this->db->exec("ALTER TABLE `blog_posts` " . implode(', ', array_map(static fn($c) => $needed[$c], $missing)));
                $cols = array_merge($cols, $missing);
            } catch (\Throwable $e) {
                // Shared host may disallow ALTER TABLE; caller safely omits missing columns.
            }
        }
        return $cols;
    }

    private function uniqueSlug(string $base, int $ignoreId = 0): string {
        $base = mb_substr($base, 0, 195);
        $slug = $base;
        $i    = 2;
        $stmt = $this->db->prepare("SELECT id FROM blog_posts WHERE slug = ? LIMIT 1");
        while (true) {
            $stmt->execute([$slug]);
            $row = $stmt->fetch();
            if (!$row || (int) $row['id'] === $ignoreId) {
                return $slug;
            }
            $slug = $base . '-' . $i;
            $i++;
        }
    }
}
