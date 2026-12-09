resource "aws_security_group" "redis" {
  name        = "pricepilot-${var.environment}-redis-sg"
  description = "Allow Redis traffic only from ECS tasks"
  vpc_id      = aws_vpc.main.id

  ingress {
    from_port       = 6379
    to_port         = 6379
    protocol        = "tcp"
    security_groups = [aws_security_group.ecs_tasks.id]
  }
}

resource "aws_elasticache_subnet_group" "main" {
  name       = "pricepilot-${var.environment}-redis-subnets"
  subnet_ids = aws_subnet.private[*].id
}

resource "aws_elasticache_replication_group" "redis" {
  replication_group_id = "pricepilot-${var.environment}-redis"
  description          = "PricePilot Redis cache and background queue"
  node_type            = var.redis_node_type
  num_cache_clusters   = 2
  engine_version       = "7.1"
  port                 = 6379
  at_rest_encryption_enabled = true
  transit_encryption_enabled = true
  subnet_group_name    = aws_elasticache_subnet_group.main.name
  security_group_ids   = [aws_security_group.redis.id]
}
