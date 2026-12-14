<?php
declare(strict_types=1);

// Обработчик регистрации. Настройки подключения описаны в README.md.
// Для существующей БД при необходимости измените три имени ниже.
const USERS_TABLE = 'users';
const NAME_COLUMN = 'name';
const PASSWORD_COLUMN = 'password';

session_start([
    'use_strict_mode' => 1,
    'cookie_httponly' => true,
    'cookie_secure' => !empty($_SERVER['HTTPS']) && $_SERVER['HTTPS'] !== 'off',
    'cookie_samesite' => 'Lax',
]);
header('Cache-Control: no-store');
header('X-Content-Type-Options: nosniff');

function redirect(array $flash = []): never
{
    $_SESSION['register_flash'] = $flash;
    session_write_close();
    header('Location: register.php', true, 303);
    exit;
}

function postString(string $key): string
{
    return is_string($_POST[$key] ?? null) ? $_POST[$key] : '';
}

function connectDatabase(): PDO
{
    $dsn = getenv('CALCULATOR_DB_DSN');
    $standalone = $dsn === false || $dsn === '';
    if ($standalone) {
        // При запуске с -t webdev файл базы находится вне публичной директории.
        $dsn = 'sqlite:' . dirname(__DIR__) . '/calculator-users.sqlite';
    }
    $db = new PDO($dsn, getenv('CALCULATOR_DB_USER') ?: null,
        getenv('CALCULATOR_DB_PASSWORD') !== false ? getenv('CALCULATOR_DB_PASSWORD') : null, [
            PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
            PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
        ]);
    if ($standalone) {
        $db->exec('PRAGMA busy_timeout = 5000');
        $db->exec('CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL
        )');
    }
    if ($db->getAttribute(PDO::ATTR_DRIVER_NAME) === 'mysql') {
        $db->setAttribute(PDO::ATTR_EMULATE_PREPARES, false);
    }
    return $db;
}

if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') {
    redirect();
}

// Проверяем CSRF до обработки пользовательских данных.
$token = postString('csrf_token');
$expected = $_SESSION['register_csrf'] ?? '';
if ($expected === '' || !hash_equals($expected, $token)) {
    redirect(['errors' => ['general' => 'Сессия формы устарела. Попробуйте ещё раз.']]);
}

$name = trim(postString('name'));
$password = postString('password');
$confirm = postString('password_confirm');
$errors = [];

// Проверки выполняются на сервере, даже если отключена HTML-валидация.
if (!preg_match('/\A[\p{L}\p{N}_.-]{3,32}\z/u', $name)) {
    $errors['name'] = 'Введите имя из 3–32 разрешённых символов.';
}
if (strlen($password) > 72 || str_contains($password, "\0") ||
    !preg_match('/\A.{8,}\z/us', $password)) {
    $errors['password'] = 'Пароль должен содержать не менее 8 символов и не более 72 байт.';
}
if ($confirm === '' || $password !== $confirm) {
    $errors['password_confirm'] = 'Пароли не совпадают.';
}
// Не сохраняем пароли в сессии и не возвращаем их в форму.
$savedName = strlen($name) <= 128 ? $name : '';
if ($errors) {
    redirect(['errors' => $errors, 'name' => $savedName]);
}

$table = USERS_TABLE;
$nameColumn = NAME_COLUMN;
$passwordColumn = PASSWORD_COLUMN;
try {
    $db = connectDatabase();
    $hash = password_hash($password, PASSWORD_DEFAULT);
    $stmt = $db->prepare("INSERT INTO $table ($nameColumn, $passwordColumn) VALUES (:name, :password)");
    try {
        $stmt->execute(['name' => $name, 'password' => $hash]);
    } catch (PDOException $ex) {
        // Ограничение UNIQUE защищает и от одновременных регистраций.
        if (in_array((string) $ex->getCode(), ['23000', '23505'], true)) {
            $check = $db->prepare("SELECT 1 FROM $table WHERE $nameColumn = :name");
            $check->execute(['name' => $name]);
            if ($check->fetchColumn() !== false) {
                redirect(['errors' => ['name' => 'Это имя пользователя уже занято.'], 'name' => $savedName]);
            }
        }
        throw $ex;
    }
} catch (Throwable $ex) {
    // Технические подробности не выводятся пользователю.
    error_log('Registration failed: ' . get_class($ex) . ' (code ' . $ex->getCode() . ')');
    redirect(['errors' => ['general' => 'Не удалось зарегистрироваться. Попробуйте позже.'], 'name' => $savedName]);
}

session_regenerate_id(true);
unset($_SESSION['register_csrf']);
// POST/Redirect/GET: обновление страницы не отправляет регистрацию повторно.
redirect(['success' => true]);
