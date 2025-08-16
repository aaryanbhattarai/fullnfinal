<?php
// navbar.php
// Shared navigation bar for all pages.

if (session_status() === PHP_SESSION_NONE) {
    session_start();
}

$user_name = $_SESSION['user_name'] ?? 'User';
?>

<nav class="navbar">
    <ul>
        <li class="navbar-brand">
            <span class="brand-text">Inventory Forecast</span>
        </li>
        <li><a href="dashboard.php">Dashboard</a></li>
           <li><a href="business_insights.php">Business Information</a></li>
           <li><a href="upload_data.php">Upload Data</a></li>
        <li><a href="results.php">View Results</a></li>
       
<li class="logout"><a href="logout.php">Logout (<?php echo htmlspecialchars($user_name); ?>)</a></li>
    </ul>
</nav>
