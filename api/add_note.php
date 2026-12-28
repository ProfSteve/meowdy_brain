<?php
header('Content-Type: application/json');

$db = new PDO('sqlite:' . __DIR__ . '/../data/meowdybrain.db');
$db->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);

$input = json_decode(file_get_contents('php://input'), true);
if (!is_array($input)) {
    $input = $_POST;
}

$content = trim((string)($input['content'] ?? ''));
$tags = is_array($input['tags'] ?? null) ? $input['tags'] : [];

if ($content === '') {
    http_response_code(400);
    echo json_encode(['status' => 'error', 'message' => 'Content is required.']);
    exit;
}

$stmt = $db->prepare('INSERT INTO notes (content) VALUES (?)');
$stmt->execute([$content]);
$note_id = (int)$db->lastInsertId();

$findTag = $db->prepare('SELECT id FROM tags WHERE name = ?');
$insertTag = $db->prepare('INSERT INTO tags (name) VALUES (?)');
$linkTag = $db->prepare('INSERT OR IGNORE INTO note_tags (note_id, tag_id) VALUES (?, ?)');

foreach ($tags as $rawTag) {
    $tag_name = trim((string)$rawTag);
    if ($tag_name === '') continue;

    $findTag->execute([$tag_name]);
    $tag_id = $findTag->fetchColumn();
    if (!$tag_id) {
        $insertTag->execute([$tag_name]);
        $tag_id = (int)$db->lastInsertId();
    }
    $linkTag->execute([$note_id, $tag_id]);
}

echo json_encode(['status' => 'success', 'note_id' => $note_id]);
