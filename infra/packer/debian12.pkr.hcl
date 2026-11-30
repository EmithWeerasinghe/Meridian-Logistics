packer {
  required_version = ">= 1.11.0, < 1.12.0"
  required_plugins {
    vmware = {
      source  = "github.com/hashicorp/vmware"
      version = "= 1.0.11"
    }
    vagrant = {
      source  = "github.com/hashicorp/vagrant"
      version = "= 1.1.5"
    }
  }
}

# Debian 12 (bookworm) netinst, pinned. Checksum verified against the Debian CD
# signing key (SHA256SUMS.sign) before pinning. When a point release moves to the
# archive, update all three together.
variable "debian_version" {
  type    = string
  default = "12.15.0"
}

variable "iso_url" {
  type    = string
  default = "https://cdimage.debian.org/cdimage/archive/12.15.0/amd64/iso-cd/debian-12.15.0-amd64-netinst.iso"
}

variable "iso_checksum" {
  type    = string
  default = "sha256:cd4462c06aa8892e692c0c4b9c17802f38c8ab8690e85cbfb5ccaa5956e9af17"
}

# Keep large build output off C:. MERIDIAN_BUILD_ROOT (when set) sends it to a
# roomy drive; otherwise it falls back to ./output (portable default).
# env() is only valid in a variable default, so it is read here, not in locals.
variable "build_root" {
  type    = string
  default = env("MERIDIAN_BUILD_ROOT")
}

locals {
  out_root = var.build_root != "" ? "${var.build_root}/packer-output" : "output"
}

source "vmware-iso" "debian" {
  vm_name          = "meridian-debian12"
  guest_os_type    = "debian12-64"
  iso_url          = var.iso_url
  iso_checksum     = var.iso_checksum
  output_directory = "${local.out_root}/vm-meridian-debian12"
  cpus             = 2
  memory           = 2048
  disk_size        = 20480
  http_directory   = "http"
  ssh_username     = "vagrant"
  ssh_password     = "vagrant"
  ssh_timeout      = "30m"
  shutdown_command = "echo 'vagrant' | sudo -S shutdown -P now"
  shutdown_timeout = "15m"
  # Run headless: with the Workstation GUI open, VMware keeps the VM files locked
  # on power-off and Packer's cleanup fails on the .scoreboard file.
  headless             = true
  # VNC carries the boot command. Workstation 17 refuses Packer's password-
  # protected VNC, so disable the password and pin a loopback port range.
  vnc_bind_address     = "127.0.0.1"
  vnc_disable_password = true
  vnc_port_min         = 5920
  vnc_port_max         = 5950
  boot_wait            = "5s"
  # net.ifnames=0 biosdevname=0: name NICs eth0/eth1 independent of PCI slot.
  # Without this, Debian's predictable names follow the slot, and when Vagrant
  # reassigns the clone's adapter slot the box's DHCP config is orphaned and the
  # VM never gets a management IP ("Waiting for the VM to receive an address").
  boot_command = [
    "<esc><wait>",
    "install auto=true priority=critical net.ifnames=0 biosdevname=0 ",
    "preseed/url=http://{{ .HTTPIP }}:{{ .HTTPPort }}/preseed.cfg ",
    "<enter>"
  ]
}

build {
  sources = ["source.vmware-iso.debian"]

  provisioner "shell" {
    execute_command = "echo 'vagrant' | sudo -S bash '{{ .Path }}'"
    inline = [
      "apt-get update",
      "apt-get install -y --no-install-recommends python3 python3-apt python3-pip openssh-server sudo open-vm-tools nftables rsync",
      # Bake the well-known Vagrant insecure public key so `vagrant up` can log in
      # on first boot; insert_key=true then replaces it with a per-VM key.
      "mkdir -p /home/vagrant/.ssh",
      "echo 'ssh-rsa AAAAB3NzaC1yc2EAAAABIwAAAQEA6NF8iallvQVp22WDkTkyrtvp9eWW6A8YVr+kz4TjGYe7gHzIw+niNltGEFHzD8+v1I2YJ6oXevct1YeS0o9HZyN1Q9qgCgzUFtdOKLv6IedplqoPkcmF0aYet2PkEDo3MlTBckFXPITAMzF8dJSIFo9D8HfdOV0IAdx4O7PtixWKn5y2hMNG0zQPyUecp4pzC6kivAIhyfHilFR61RGL+GPXQ2MWZWFYbAGjyiYJnAmCP3NOTd0jMZEnDkbUvxhMmBYSdETk1rRgm+R4LOzFUGaHqHDLKLX+FIPKcF96hrucXzcWyLbIbEgE98OHlnVYCzRdK8jlqm8tehUc9c9WhQ== vagrant insecure public key' > /home/vagrant/.ssh/authorized_keys",
      "chmod 700 /home/vagrant/.ssh",
      "chmod 600 /home/vagrant/.ssh/authorized_keys",
      "chown -R vagrant:vagrant /home/vagrant/.ssh",
      "systemctl enable ssh",
      # open-vm-tools lets VMware see the power-off, so shutdown is clean (no hard stop).
      "systemctl enable --now open-vm-tools",
      "apt-get clean",
      "sync",
    ]
  }

  post-processor "vagrant" {
    # Packer's vagrant post-processor tags VMware boxes as "vmware"; the box is
    # retagged to "vmware_desktop" at add time (the vagrant-vmware-desktop provider).
    provider_override = "vmware"
    output            = "${local.out_root}/meridian-debian12.box"
  }
}
