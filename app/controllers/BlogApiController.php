<?php
require_once ROOT_PATH . '/app/controllers/BaseController.php';
require_once ROOT_PATH . '/app/helpers/BlogPublisher.php';

/**
 * Authenticated JSON API endpoint for creating blog drafts from automation tools.
 *
 * Expects POST JSON with Authorization: Bearer <BLOG_WEBHOOK_TOKEN>.
 * Posts default to draft (`is_published = 0`) unless explicitly given
 * `"status": "publish"`.
 */
class BlogApiController extends BaseController {

    public function store(): void {
        if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
            $this->json(['ok' => false, 'error' => 'Method not allowed'], 405);
        }

        $configuredToken = defined('BLOG_WEBHOOK_TOKEN') ? BLOG_WEBHOOK_TOKEN : '';
        if ($configuredToken === '') {
            $this->json(['ok' => false, 'error' => 'Blog API token is not configured'], 503);
        }

        $authHeader  = $_SERVER['HTTP_AUTHORIZATION'] ?? $_SERVER['REDIRECT_HTTP_AUTHORIZATION'] ?? '';
        $headerToken = $_SERVER['HTTP_X_BLOG_TOKEN'] ?? '';
        $bearerToken = '';
        if (preg_match('/^Bearer\s+(.+)$/i', trim($authHeader), $m)) {
            $bearerToken = trim($m[1]);
        } elseif ($headerToken !== '') {
            $bearerToken = trim($headerToken);
        }
        if ($bearerToken === '' || !hash_equals($configuredToken, $bearerToken)) {
            $this->json(['ok' => false, 'error' => 'Unauthorized'], 401);
        }

        if (!$this->db) {
            $this->json(['ok' => false, 'error' => 'Database unavailable'], 503);
        }

        $raw  = file_get_contents('php://input') ?: '';
        $data = json_decode($raw, true);
        if (!is_array($data)) {
            $this->json(['ok' => false, 'error' => 'Invalid JSON payload'], 400);
        }

        try {
            $result = BlogPublisher::insert($this->db, $data);
            $this->json(['ok' => true] + $result, 201);
        } catch (InvalidArgumentException $e) {
            $this->json(['ok' => false, 'error' => $e->getMessage()], 422);
        } catch (Throwable $e) {
            $this->json(['ok' => false, 'error' => $e->getMessage()], 500);
        }
    }
}
