<?php
/**
 * CLI-only direct publisher for local Ecotechservice blog_posts insertion (no API key needed).
 * Reads JSON payload from STDIN and outputs JSON result.
 */
if (PHP_SAPI !== 'cli') {
    http_response_code(403);
    exit('Forbidden');
}

require_once __DIR__ . '/../../config/config.php';
require_once __DIR__ . '/../../config/database.php';
require_once __DIR__ . '/../helpers/Security.php';
require_once __DIR__ . '/../helpers/Helpers.php';
require_once __DIR__ . '/../helpers/BlogPublisher.php';

$raw  = stream_get_contents(STDIN) ?: '';
$data = json_decode($raw, true);
if (!is_array($data)) {
    fwrite(STDERR, "Invalid JSON payload\n");
    exit(1);
}

try {
    $db     = Database::getInstance();
    $result = BlogPublisher::insert($db, $data);
    echo json_encode(['ok' => true] + $result, JSON_UNESCAPED_SLASHES) . PHP_EOL;
} catch (Throwable $e) {
    fwrite(STDERR, $e->getMessage() . "\n");
    exit(1);
}
