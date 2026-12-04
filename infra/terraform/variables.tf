# Значения, которые могут отличаться у разных пар.
# Пароль здесь учебный и нужен только на своей машине. Настоящие пароли

variable "project_name" {
  description = "Приставка в именах создаваемых объектов"
  type        = string
  default     = "praktikum"
}

variable "ansible_host" {
  description = "Адрес опубликованных SSH-портов: 127.0.0.1 для WSL, host.docker.internal для Docker-контроллера"
  type        = string
  default     = "127.0.0.1"
  validation {
    condition     = can(regex("^[A-Za-z0-9._:-]+$", var.ansible_host))
    error_message = "Адрес должен быть hostname или IP без пробелов."
  }
}

variable "ssh_public_key_path" {
  description = "Путь к вашему открытому ключу — он кладётся на «серверы»"
  type        = string
  default     = "~/.ssh/id_ed25519.pub"
}

variable "server_count" {
  description = "Сколько учебных «серверов» поднимать"
  type        = number
  default     = 2
}

variable "ssh_base_port" {
  description = "Первый порт для входа на «серверы»: 2201, 2202, …"
  type        = number
  default     = 2201
}

variable "app_base_port" {
  description = "Первый порт приложения на «серверах»: 8101, 8102, …"
  type        = number
  default     = 8101
}

variable "db_user" {
  description = "Пользователь базы данных"
  type        = string
  default     = "praktikum"
}

variable "db_password" {
  description = "Пароль из TF_VAR_db_password; не хранить в tfvars или Git"
  type        = string
  sensitive   = true
  nullable    = false
  validation {
    condition     = length(var.db_password) >= 16
    error_message = "Передайте пароль не короче 16 символов через TF_VAR_db_password."
  }
}

variable "db_name" {
  description = "Имя базы данных"
  type        = string
  default     = "accounts"
}

variable "db_port" {
  description = "Порт, на котором база данных видна на вашей машине"
  type        = number
  default     = 15433
}
