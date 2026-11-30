<?php
require_once ROOT_PATH . '/app/controllers/BaseController.php';

class ProjectsController extends BaseController {

    public function index(): void {
        self::seedProjectsIfEmpty($this->db);

        $category = Security::sanitize($_GET['cat'] ?? '');
        $allowed  = ['website','marketing','template','mobile','other'];

        // Ignore unknown categories outright, so the heading, the active
        // filter pill, and the canonical URL never reflect a bogus value.
        if (!in_array($category, $allowed, true)) {
            $category = '';
        }

        $sql = "SELECT * FROM projects WHERE is_active = 1";
        $params = [];

        if ($category) {
            $sql    .= " AND category = ?";
            $params[] = $category;
        }
        $sql .= " ORDER BY sort_order ASC, created_at DESC";

        $stmt = $this->db->prepare($sql);
        $stmt->execute($params);
        $projects = $stmt->fetchAll();

        // Per-category totals so the filter bar can show live counts
        $countStmt = $this->db->query(
            "SELECT category, COUNT(*) AS total
             FROM projects
             WHERE is_active = 1
             GROUP BY category"
        );
        $categoryCounts = ['' => 0];
        foreach ($countStmt->fetchAll() as $row) {
            $categoryCounts[$row['category']] = (int)$row['total'];
            $categoryCounts[''] += (int)$row['total'];
        }

        $this->view('projects', [
            'projects'        => $projects,
            'activeCategory'  => $category,
            'categoryCounts'  => $categoryCounts,
            'pageTitle'       => 'Project & Client Case Studies — ' . APP_NAME,
            'metaDescription' => 'Explore our Project of web applications, e-commerce platforms, mobile apps, and digital campaigns built with modern tech stacks and responsive design.',
            'metaKeywords'    => 'web development Project, custom software projects, ecommerce case studies, mobile application Project, client work',
            'canonicalPath'   => 'projects' . ($category ? '?cat=' . urlencode($category) : ''),
        ]);
    }

    public function showDetail(): void {
        self::seedProjectsIfEmpty($this->db);

        $slug = Security::sanitize($_GET['slug'] ?? '');
        if (!$slug) {
            redirect(url('projects'));
        }

        $stmt = $this->db->prepare(
            "SELECT * FROM projects WHERE slug = ? AND is_active = 1"
        );
        $stmt->execute([$slug]);
        $project = $stmt->fetch();

        if (!$project) {
            http_response_code(404);
            require_once ROOT_PATH . '/app/views/errors/404.php';
            return;
        }

        $imgStmt = $this->db->prepare(
            "SELECT * FROM project_images WHERE project_id = ? ORDER BY sort_order ASC"
        );
        $imgStmt->execute([$project['id']]);
        $images = $imgStmt->fetchAll();

        // Related work: same category first, then fill from anything else
        $relStmt = $this->db->prepare(
            "SELECT title, slug, category, thumbnail, live_url, description
             FROM projects
             WHERE is_active = 1 AND id <> ?
             ORDER BY (category = ?) DESC, sort_order ASC, created_at DESC
             LIMIT 3"
        );
        $relStmt->execute([$project['id'], $project['category']]);
        $related = $relStmt->fetchAll();

        $this->view('project_detail', [
            'project'         => $project,
            'images'          => $images,
            'related'         => $related,
            'pageTitle'       => $project['title'] . ' — Case Study | ' . APP_NAME,
            'metaDescription' => truncate(strip_tags($project['description']), 155, ''),
            'metaKeywords'    => $project['title'] . ', ' . $project['tech_stack'] . ', case study, web development, ' . APP_NAME,
            'canonicalPath'   => 'projects/view?slug=' . urlencode($project['slug']),
            'ogImage'         => !empty($project['thumbnail']) ? uploadUrl($project['thumbnail']) : null,
        ]);
    }

    public static function seedProjectsIfEmpty(?\PDO $db): void {
        if (!$db) return;
        static $checked = false;
        if ($checked) return;
        $checked = true;

        try {
            $db->exec("CREATE TABLE IF NOT EXISTS `projects` (
              `id`            INT UNSIGNED    NOT NULL AUTO_INCREMENT,
              `title`         VARCHAR(150)    NOT NULL,
              `slug`          VARCHAR(160)    NOT NULL UNIQUE,
              `description`   TEXT            NOT NULL,
              `tech_stack`    VARCHAR(255)    DEFAULT NULL,
              `category`      ENUM('website','marketing','template','mobile','other') NOT NULL DEFAULT 'website',
              `thumbnail`     VARCHAR(255)    DEFAULT NULL,
              `live_url`      VARCHAR(255)    DEFAULT NULL,
              `github_url`    VARCHAR(255)    DEFAULT NULL,
              `is_featured`   TINYINT(1)      NOT NULL DEFAULT 0,
              `is_active`     TINYINT(1)      NOT NULL DEFAULT 1,
              `sort_order`    SMALLINT        NOT NULL DEFAULT 0,
              `created_at`    TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP,
              `updated_at`    TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
              PRIMARY KEY (`id`),
              INDEX `idx_projects_category` (`category`),
              INDEX `idx_projects_featured` (`is_featured`)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;");

            $count = (int)$db->query("SELECT COUNT(*) FROM projects")->fetchColumn();
            if ($count === 0) {
                $projects = [
                    [
                        'title'       => 'Pandey Reality',
                        'slug'        => 'pandey-reality',
                        'description' => 'Premium real estate platform for Pandey Reality, Mumbai. Features MahaRERA-verified luxury property listings including 2, 3 & 4 BHK apartments across Bandra East, BKC, and Santacruz with verified property search and inquiry workflow.',
                        'tech_stack'  => 'HTML5, CSS3, JavaScript, PHP, MySQL, SEO',
                        'category'    => 'website',
                        'live_url'    => 'https://pandeyreality.com/',
                        'is_featured' => 1,
                        'is_active'   => 1,
                        'sort_order'  => 1,
                    ],
                    [
                        'title'       => 'Apna Cleaning',
                        'slug'        => 'apna-cleaning',
                        'description' => 'Professional home and commercial cleaning services booking platform. Features an easy appointment booking flow, service catalog for residential and deep cleaning packages, and instant WhatsApp booking integration.',
                        'tech_stack'  => 'React, Vite, JavaScript, CSS3, WhatsApp Integration',
                        'category'    => 'website',
                        'thumbnail'   => 'assets/img/projects/apna-cleaning.jpg',
                        'live_url'    => 'https://apnacleaning.in/',
                        'is_featured' => 1,
                        'is_active'   => 1,
                        'sort_order'  => 2,
                    ],
                    [
                        'title'       => 'Kranti Furnitures & Electronics',
                        'slug'        => 'kranti-furniture',
                        'description' => 'Modern digital showroom for Prayagraj\'s trusted furniture and electronics retailer. Showcases smart TVs, beds, sofas, recliners and home appliances with product categories and customer inquiry workflows.',
                        'tech_stack'  => 'HTML5, Tailwind CSS, JavaScript, Material Symbols',
                        'category'    => 'website',
                        'live_url'    => 'https://krantifurniture.in/',
                        'is_featured' => 1,
                        'is_active'   => 1,
                        'sort_order'  => 3,
                    ],
                    [
                        'title'       => 'Yaswant.co.in — Developer Portfolio',
                        'slug'        => 'yaswant-portfolio',
                        'description' => 'Official portfolio and developer ecosystem for Yaswant Pandey, Founder & Technical Director at Ecotech Service. Features 26+ browser-based cybersecurity & developer utilities, online image tools, and resume studio.',
                        'tech_stack'  => 'React, TypeScript, Vite, Tailwind CSS',
                        'category'    => 'website',
                        'thumbnail'   => 'assets/img/projects/yaswant-portfolio.jpg',
                        'live_url'    => 'https://yaswant.co.in/',
                        'is_featured' => 1,
                        'is_active'   => 1,
                        'sort_order'  => 4,
                    ],
                    [
                        'title'       => 'Ecotech AI Platform',
                        'slug'        => 'ecotech-ai',
                        'description' => 'Enterprise AI and custom software solutions platform covering business digitalization, automation pipelines, and sustainable technology.',
                        'tech_stack'  => 'HTML5, CSS3, JavaScript, AI Integration',
                        'category'    => 'website',
                        'live_url'    => 'https://ecotech.ai/',
                        'is_featured' => 1,
                        'is_active'   => 1,
                        'sort_order'  => 5,
                    ],
                    [
                        'title'       => 'Eco-Tech Engineering',
                        'slug'        => 'ecotech-engineering',
                        'description' => 'Corporate engineering services website for Eco-Tech Engineering covering OCEMS, CEMS, AAQMS, flow measurement, industrial instrumentation, and AMC services.',
                        'tech_stack'  => 'Bootstrap 5, Font Awesome, AOS Animations, PHP, CSS3',
                        'category'    => 'website',
                        'live_url'    => 'https://www.ecotechengineering.in/',
                        'is_featured' => 0,
                        'is_active'   => 1,
                        'sort_order'  => 6,
                    ],
                ];

                $stmt = $db->prepare(
                    "INSERT INTO projects (title, slug, description, tech_stack, category, thumbnail, live_url, is_featured, is_active, sort_order)
                     VALUES (:title, :slug, :description, :tech_stack, :category, :thumbnail, :live_url, :is_featured, :is_active, :sort_order)"
                );
                foreach ($projects as $p) {
                    $p['thumbnail'] = $p['thumbnail'] ?? null;
                    $stmt->execute($p);
                }
            } else {
                $db->exec("UPDATE projects SET live_url = 'https://apnacleaning.in/', thumbnail = 'assets/img/projects/apna-cleaning.jpg' WHERE slug = 'apna-cleaning' OR title LIKE '%Apna Cleaning%'");
                $db->exec("UPDATE projects SET thumbnail = 'assets/img/projects/yaswant-portfolio.jpg' WHERE slug = 'yaswant-portfolio' OR title LIKE '%Yaswant%'");
            }
        } catch (\Throwable $e) {
            // Silently ignore if table check fails
        }
    }
}
