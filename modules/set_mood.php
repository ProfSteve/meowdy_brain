<?php
$db = new PDO('sqlite:' . __DIR__ . '/../data/meowdybrain.db');
$db->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);

$mood = trim((string)($_POST['mood'] ?? ''));
if ($mood !== '') {
    $stmt = $db->prepare('INSERT INTO moods (mood) VALUES (?)');
    $stmt->execute([$mood]);
}
header('Location: ../index.php');
exit();
