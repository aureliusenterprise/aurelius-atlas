# Secrets Management

This guide explains how to manage secrets in the project repository. Secrets are sensitive information,
including API keys, passwords, and other sensitive data. Do not share them publicly. The repository uses them
for testing and deployment, so share them securely.

## Getting started

The development container includes the tools to manage secrets. The repository uses
[`SOPS`](https://github.com/getsops/sops) to manage secrets. SOPS encrypts and decrypts configuration files.

??? QUESTION "How do I identify encrypted files?"

    Encrypted files have the `.enc` extension. For example, the `.env.enc` file is an encrypted version of the
    `.env` file.

The development container generates a unique key pair during initial setup. The key pair contains a public key
and a private key. It is stored in the `secrets/keys.txt` file.

??? QUESTION "I lost my key pair. What do I do?"

    You can generate a new key pair by running the following command:

    ```bash
    nx keygen
    ```

!!! DANGER "Security Warning"

    Only your public key can be safely shared. Do not share the private key with anyone!

## Registering a new key pair

To register a new key pair, extend the `.sops.yaml` file in the project root directory. Add your **public**
key to the list of `age` keys. Separate each key with a comma and a newline.

```yaml
creation_rules:
    - age: >-
          <KEY1>,
          <KEY2>,
          <KEY3>
```

Create a new branch and commit your changes. After you push the branch to GitHub, create a pull request to
merge the changes into the `main` branch. Have a team member review and approve the pull request. After the
merge, a GitHub action rotates the encryption on all encrypted files in the repository to include your public
key. It pushes the re-encrypted files to `main`.

```mermaid
graph LR
    K[Add your public key to .sops.yaml] -->|PR| RV[Team review]
    RV -->|approve + merge| RT[Rotation workflow]
    RT -->|re-encrypts all .env.enc| M[main]
    M --> Y[You can decrypt]
```

Review is the security gate. Rotation runs only on `main`, so a key works only after a human verifies it.

!!! IMPORTANT "Reviewing .sops.yaml changes is the security gate"

    The rotation workflow holds the key that decrypts every `.env.enc` in the repository. It deliberately runs
    only on `main`, never on pull requests. It can therefore only re-encrypt to recipients that are already
    merged. This makes the review of the `.sops.yaml` diff the single point of control. Make sure that every
    added recipient key belongs to a known team member before approving the merge. Never merge a key you
    cannot attribute to a person.

!!! NOTE "Use a descriptive pull request title"

    The pull request title must clearly indicate that you are adding a new key pair and for which user it is
    intended. This helps track who has access to the secrets in the repository.

Once the pull request is merged, pull the changes to your local repository. You can now decrypt and encrypt
secrets using your private key.

## Decrypting Secrets

After the encryption on the files you need to access is rotated, you can decrypt them using your private key.

!!! TIP "Automatic Decryption with Nx"

    Every project that uses encrypted settings has an `Nx` target to decrypt the settings. Decryption runs
    automatically when you run the `serve`, `test`, or `e2e` targets.

If you need to decrypt the settings manually, you can run the following command:

```bash
nx decrypt <project-name>
```

Replace `<project-name>` with the name of the project you are working on. This decrypts the `.env.enc` file
and saves the contents to a corresponding `.env` file.

!!! DANGER "Security Warning"

    Do not commit your decrypted `.env` file to version control or share the contents with anyone!

## Encrypting Secrets

To encrypt the `.env` file after making changes, run the following command:

```bash
nx encrypt <project-name>
```

Replace `<project-name>` with the name of the project you are working on. This encrypts the `.env` file for
that project and saves the contents to a corresponding `.env.enc` file.
