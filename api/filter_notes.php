<?php
header('Content-Type: application/json');

$db = new PDO('sqlite:' . __DIR__ . '/../data/meowdybrain.db');
$db->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);

$input = json_decode(file_get_contents('php://input'), true);
if (!is_array($input)) {
    $input = $_POST;
}

$tags = array_values(array_filter(array_map('trim', (array)($input['tags'] ?? []))));
if (empty($tags)) {
    echo json_encode(['status' => 'success', 'notes' => []]);
    exit;
}

$placeholders = implode(',', array_fill(0, count($tags), '?'));
$sql = "
  SELECT n.id, n.content, n.created_at
  FROM notes n
  JOIN note_tags nt ON n.id = nt.note_id
  JOIN tags t ON nt.tag_id = t.id
  WHERE t.name IN ($placeholders)
  GROUP BY n.id
  HAVING COUNT(DISTINCT t.name) = ?
";

$stmt = $db->prepare($sql);
$stmt->execute([...$tags, count($tags)]);
$filteredNotes = $stmt->fetchAll(PDO::FETCH_ASSOC);

echo json_encode(['status' => 'success', 'notes' => $filteredNotes]);
