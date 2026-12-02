<?php
/**
 * Shared blog post persistence helper for CLI and authenticated API endpoints.
 */
final class BlogPublisher {

    /**
     * Insert (or update when `update` is true) a blog post in `blog_posts`.
     * Defaults to draft (`is_published = 0`).
     *
     * @param array<string,mixed> $data
     * @return array{id:int,slug:string,status:string,url:string}
     */
    public static function insert(PDO $db, array $data): array {
        $title   = Security::sanitize((string) ($data['title'] ?? ''));
        $body    = trim((string) ($data['html'] ?? $data['body'] ?? ''));
        $excerpt = Security::sanitize((string) ($data['excerpt'] ?? ''));

        if (mb_strlen($title) < 3 || $body === '') {
            throw new InvalidArgumentException('Fields title and html are required');
        }

        $baseSlug = slugify((string) ($data['slug'] ?? '')) ?: slugify($title) ?: 'post';
        $wantUpdate = !empty($data['update']);

        $status      = strtolower((string) ($data['status'] ?? 'draft'));
        $isPublished = ($status === 'publish') ? 1 : 0;
        $publishedAt = $isPublished ? date('Y-m-d H:i:s') : null;

        $thumbnail  = self::normalizeThumbnail((string) ($data['thumbnail'] ?? ''));
        $youtubeUrl = normalizeYoutubeUrl((string) ($data['youtube_url'] ?? ''));

        $rawKeywords = $data['keywords'] ?? '';
        if (is_array($rawKeywords)) {
            $rawKeywords = implode(', ', array_filter(array_map(
                static fn($k) => Security::sanitize((string) $k),
                $rawKeywords
            )));
        } else {
            $rawKeywords = Security::sanitize((string) $rawKeywords);
        }

        $metaTitle = mb_substr(Security::sanitize((string) ($data['meta_title'] ?? $title)), 0, 255);
        $metaDesc  = mb_substr($excerpt ?: truncate(strip_tags($body), 155, ''), 0, 320);
        $metaKw    = mb_substr($rawKeywords, 0, 255);

        $userId = (int) $db->query(
            "SELECT id FROM users WHERE is_active = 1 ORDER BY id ASC LIMIT 1"
        )->fetchColumn();

        if ($userId <= 0) {
            throw new RuntimeException('No active author user found in users table');
        }

        $existingId = null;
        if ($wantUpdate) {
            $find = $db->prepare("SELECT id, thumbnail FROM blog_posts WHERE slug = ? LIMIT 1");
            $find->execute([$baseSlug]);
            $found = $find->fetch();
            if ($found) {
                $existingId = (int) $found['id'];
                if ($thumbnail === null && !empty($found['thumbnail'])) {
                    $thumbnail = (string) $found['thumbnail'];
                }
            }
        }

        $slug = $existingId ? $baseSlug : self::uniqueSlug($db, $baseSlug);

        $columns = [
            'user_id'      => $userId,
            'title'        => mb_substr($title, 0, 200),
            'slug'         => $slug,
            'excerpt'      => $excerpt ?: null,
            'body'         => $body,
            'thumbnail'    => $thumbnail,
            'is_published' => $isPublished,
            'published_at' => $publishedAt,
        ];

        $existingCols = self::tableColumns($db, 'blog_posts');
        if (!in_array('youtube_url', $existingCols, true)) {
            try {
                $db->exec("ALTER TABLE `blog_posts` ADD COLUMN `youtube_url` VARCHAR(255) DEFAULT NULL AFTER `thumbnail`");
                $existingCols[] = 'youtube_url';
            } catch (Throwable $e) {
                // Shared host may disallow ALTER TABLE; fallback embeds cleanly in body below.
            }
        }
        if (in_array('youtube_url', $existingCols, true)) {
            $columns['youtube_url'] = $youtubeUrl;
        } elseif ($youtubeUrl !== null && extractYoutubeId($columns['body']) === null) {
            $columns['body'] = youtubeSectionHtml($youtubeUrl, $columns['title']) . "\n" . $columns['body'];
        }
        if (in_array('meta_title', $existingCols, true)) {
            $columns['meta_title'] = $metaTitle ?: null;
        }
        if (in_array('meta_description', $existingCols, true)) {
            $columns['meta_description'] = $metaDesc ?: null;
        }
        if (in_array('meta_keywords', $existingCols, true)) {
            $columns['meta_keywords'] = $metaKw ?: null;
        }

        if ($existingId) {
            $setCols = array_keys($columns);
            $assigns = implode(', ', array_map(static fn($c) => "`{$c}` = ?", $setCols));
            $stmt = $db->prepare("UPDATE blog_posts SET {$assigns} WHERE id = ?");
            $vals = array_values($columns);
            $vals[] = $existingId;
            $stmt->execute($vals);
            $id = $existingId;
        } else {
            $colList      = implode(', ', array_map(static fn($c) => "`{$c}`", array_keys($columns)));
            $placeholders = implode(', ', array_fill(0, count($columns), '?'));
            $stmt = $db->prepare("INSERT INTO blog_posts ({$colList}) VALUES ({$placeholders})");
            $stmt->execute(array_values($columns));
            $id = (int) $db->lastInsertId();
        }

        return [
            'id'          => $id,
            'slug'        => $slug,
            'thumbnail'   => $thumbnail,
            'youtube_url' => $youtubeUrl,
            'status'      => $isPublished ? 'publish' : 'draft',
            'url'         => $isPublished ? url('blog/post?slug=' . urlencode($slug)) : url('admin/blog/edit?id=' . $id),
        ];
    }

    private static function normalizeThumbnail(string $thumb): ?string {
        $thumb = ltrim(str_replace('\\', '/', trim($thumb)), '/');
        if ($thumb === '' || str_contains($thumb, '..')) {
            return null;
        }
        if (!preg_match('#^blog/[A-Za-z0-9._-]+\.(png|jpe?g|webp|gif)$#i', $thumb)) {
            return null;
        }
        return $thumb;
    }

    /**
     * @return string[]
     */
    private static function tableColumns(PDO $db, string $table): array {
        $rows = $db->query("SHOW COLUMNS FROM `{$table}`")->fetchAll();
        return array_map(static fn($r) => (string) $r['Field'], $rows);
    }

    private static function uniqueSlug(PDO $db, string $base): string {
        $base = mb_substr($base, 0, 195);
        $slug = $base;
        $i    = 2;
        $stmt = $db->prepare("SELECT 1 FROM blog_posts WHERE slug = ? LIMIT 1");
        while (true) {
            $stmt->execute([$slug]);
            if (!$stmt->fetchColumn()) {
                return $slug;
            }
            $slug = $base . '-' . $i;
            $i++;
        }
    }
}
