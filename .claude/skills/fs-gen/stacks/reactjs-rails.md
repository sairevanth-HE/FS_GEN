# Stack: ReactJS + Ruby on Rails (Rails 8.1 API-only, Ruby 4.0, in memory)

- Slug: `reactjs-rails`
- Format: v2. Read `_shared/v2-project.md` and `_shared/react-vite-frontend.md` first; this file is
  the backend half.
- Reference: setter question 41682 "[ReactJS + Ruby on Rails] Coworking Billing" (Hard).
- Runtime: Ruby 4.0 (`ruby@4.0`, `.ruby-version` ruby-4.0.10), Rails 8.1 API-only with NO Active
  Record (no database, no migrations, no `db/`), Puma, RSpec. Verified
  2026-12-16 on Ruby 4.0.10 and Bundler 4.0.20: a generated Medium question installed, booted and passed every gate. Ship
  `unvalidated` only when the toolchain is missing.
- Statement: "Language: Ruby 4.0", "Framework: Ruby on Rails 8.1 (API mode)",
  "Testing Framework: RSpec", "Data Storage: In-memory storage using `backend/app/models/<store>.rb`".
  README stack line: "Ruby 4.0 · Rails 8.1 (API only) · RSpec".

## Backend file structure

```
backend/
  Gemfile  .rspec  .ruby-version  Rakefile  config.ru  rails_helper.rb   # verbatim
  bin/rails  bin/rake                                                  # verbatim (mode 755)
  config/application.rb          # verbatim except the module name (<Project>Api)
  config/boot.rb  config/environment.rb  config/puma.rb                # verbatim
  config/environments/{development,production,test}.rb                 # verbatim
  config/initializers/{cors,filter_parameter_logging,inflections}.rb   # verbatim (cors stays commented out)
  config/locales/en.yml  public/robots.txt                             # verbatim
  config/routes.rb               # scope :api, health proc + every route; complete
  app/controllers/application_controller.rb   # class ApplicationController < ActionController::API
  app/controllers/<resource>_controller.rb    # complete: params, 400/404 {error}, render json
  app/models/<store>.rb          # plain-Ruby in-memory store: Structs, constants, self.instance,
                                 #   self.reset!, seed; complete (Space)
  app/models/<logic>.rb          # plain-Ruby classes with the stubbed ticket methods (Invoice, Statement)
  spec/<feature>_spec.rb               # hidden
  sample_spec/<feature>_sample_spec.rb # sample
```

No `Gemfile.lock` is shipped (`bundle install` resolves it). `rails_helper.rb` sits at the
backend root (not in `spec/`) because both `spec/` and `sample_spec/` load it through `.rspec`,
and its `before` hook calls `<Store>.reset!` so every example starts from the seed.

## Verbatim files

```ruby
source "https://rubygems.org"

gem "rails", "~> 8.1.4"
gem "puma", ">= 6.0"

group :development, :test do
  gem "rspec-rails", "~> 8.1"
  gem "rspec_junit_formatter", "~> 0.6"
end
```

`.rspec`:

```text
--require ./rails_helper
```

`.ruby-version`:

```text
ruby-4.0.10
```

`rails_helper.rb` (change only the store class in `config.before`):

```ruby
# Shared RSpec setup for spec/ (hidden tests) and sample_spec/ (sample tests). Loaded by .rspec.
ENV["RAILS_ENV"] ||= "test"
require_relative "config/environment"
require "rspec/rails"

RSpec.configure do |config|
  config.expect_with(:rspec) { |c| c.syntax = :expect }
  config.infer_spec_type_from_file_location!
  # Every example starts from the seed data.
  config.before { Space.reset! }
end
```

`config/application.rb` (change only the module name):

```ruby
require_relative "boot"

require "rails"
# Pick the frameworks you want:
require "active_model/railtie"
# require "active_job/railtie"
# require "active_record/railtie"
# require "active_storage/engine"
require "action_controller/railtie"
# require "action_mailer/railtie"
# require "action_mailbox/engine"
# require "action_text/engine"
require "action_view/railtie"
# require "action_cable/engine"
# require "rails/test_unit/railtie"

# Require the gems listed in Gemfile, including any gems
# you've limited to :test, :development, or :production.
Bundler.require(*Rails.groups)

module CoworkingApi
  class Application < Rails::Application
    # Initialize configuration defaults for originally generated Rails version.
    config.load_defaults 8.1

    # Please, add to the `ignore` list any other `lib` subdirectories that do
    # not contain `.rb` files, or that should not be reloaded or eager loaded.
    # Common ones are `templates`, `generators`, or `middleware`, for example.
    config.autoload_lib(ignore: %w[assets tasks])

    # Configuration for the application, engines, and railties goes here.
    #
    # These settings can be overridden in specific environments using the files
    # in config/environments, which are processed later.
    #
    # config.time_zone = "Central Time (US & Canada)"
    # config.eager_load_paths << Rails.root.join("extras")

    # Only loads a smaller set of middleware suitable for API only apps.
    # Middleware like session, flash, cookies can be added back manually.
    # Skip views, helpers and assets when generating a new resource.
    config.api_only = true
  end
end
```

`config/boot.rb`, `config/environment.rb`, `config.ru`, `Rakefile`, `bin/rails`, `bin/rake`:

```ruby
ENV["BUNDLE_GEMFILE"] ||= File.expand_path("../Gemfile", __dir__)

require "bundler/setup" # Set up gems listed in the Gemfile.
```

```ruby
# Load the Rails application.
require_relative "application"

# Initialize the Rails application.
Rails.application.initialize!
```

```ruby
# This file is used by Rack-based servers to start the application.

require_relative "config/environment"

run Rails.application
Rails.application.load_server
```

```ruby
# Add your own tasks in files placed in lib/tasks ending in .rake,
# for example lib/tasks/capistrano.rake, and they will automatically be available to Rake.

require_relative "config/application"

Rails.application.load_tasks
```

```ruby
#!/usr/bin/env ruby
APP_PATH = File.expand_path("../config/application", __dir__)
require_relative "../config/boot"
require "rails/commands"
```

```text
#!/usr/bin/env ruby
require_relative "../config/boot"
require "rake"
Rake.application.run
```

`config/environments/development.rb`, `production.rb`, `test.rb`:

```ruby
require "active_support/core_ext/integer/time"

Rails.application.configure do
  # Settings specified here will take precedence over those in config/application.rb.

  # Make code changes take effect immediately without server restart.
  config.enable_reloading = true

  # Do not eager load code on boot.
  config.eager_load = false

  # Show full error reports.
  config.consider_all_requests_local = true

  # Enable server timing.
  config.server_timing = true

  # Enable/disable Action Controller caching. By default Action Controller caching is disabled.
  # Run rails dev:cache to toggle Action Controller caching.
  if Rails.root.join("tmp/caching-dev.txt").exist?
    config.public_file_server.headers = { "cache-control" => "public, max-age=#{2.days.to_i}" }
  else
    config.action_controller.perform_caching = false
  end

  # Change to :null_store to avoid any caching.
  config.cache_store = :memory_store

  # Print deprecation notices to the Rails logger.
  config.active_support.deprecation = :log

  # Highlight code that triggered redirect in logs.
  config.action_dispatch.verbose_redirect_logs = true

  # Raises error for missing translations.
  # config.i18n.raise_on_missing_translations = true

  # Annotate rendered view with file names.
  config.action_view.annotate_rendered_view_with_filenames = true

  # Raise error when a before_action's only/except options reference missing actions.
  config.action_controller.raise_on_missing_callback_actions = true
end
```

```ruby
require "active_support/core_ext/integer/time"

Rails.application.configure do
  # Settings specified here will take precedence over those in config/application.rb.

  # Code is not reloaded between requests.
  config.enable_reloading = false

  # Eager load code on boot for better performance and memory savings (ignored by Rake tasks).
  config.eager_load = true

  # Full error reports are disabled.
  config.consider_all_requests_local = false

  # Cache assets for far-future expiry since they are all digest stamped.
  config.public_file_server.headers = { "cache-control" => "public, max-age=#{1.year.to_i}" }

  # Enable serving of images, stylesheets, and JavaScripts from an asset server.
  # config.asset_host = "http://assets.example.com"

  # Assume all access to the app is happening through a SSL-terminating reverse proxy.
  config.assume_ssl = true

  # Force all access to the app over SSL, use Strict-Transport-Security, and use secure cookies.
  config.force_ssl = true

  # Skip http-to-https redirect for the default health check endpoint.
  # config.ssl_options = { redirect: { exclude: ->(request) { request.path == "/up" } } }

  # Log to STDOUT with the current request id as a default log tag.
  config.log_tags = [ :request_id ]
  config.logger   = ActiveSupport::TaggedLogging.logger(STDOUT)

  # Change to "debug" to log everything (including potentially personally-identifiable information!).
  config.log_level = ENV.fetch("RAILS_LOG_LEVEL", "info")

  # Prevent health checks from clogging up the logs.
  config.silence_healthcheck_path = "/up"

  # Don't log any deprecations.
  config.active_support.report_deprecations = false

  # Replace the default in-process memory cache store with a durable alternative.
  # config.cache_store = :mem_cache_store

  # Enable locale fallbacks for I18n (makes lookups for any locale fall back to
  # the I18n.default_locale when a translation cannot be found).
  config.i18n.fallbacks = true

  # Enable DNS rebinding protection and other `Host` header attacks.
  # config.hosts = [
  #   "example.com",     # Allow requests from example.com
  #   /.*\.example\.com/ # Allow requests from subdomains like `www.example.com`
  # ]
  #
  # Skip DNS rebinding protection for the default health check endpoint.
  # config.host_authorization = { exclude: ->(request) { request.path == "/up" } }
end
```

```ruby
# The test environment is used exclusively to run your application's
# test suite. You never need to work with it otherwise. Remember that
# your test database is "scratch space" for the test suite and is wiped
# and recreated between test runs. Don't rely on the data there!

Rails.application.configure do
  # Settings specified here will take precedence over those in config/application.rb.

  # While tests run files are not watched, reloading is not necessary.
  config.enable_reloading = false

  # Eager loading loads your entire application. When running a single test locally,
  # this is usually not necessary, and can slow down your test suite. However, it's
  # recommended that you enable it in continuous integration systems to ensure eager
  # loading is working properly before deploying your code.
  config.eager_load = ENV["CI"].present?

  # Configure public file server for tests with cache-control for performance.
  config.public_file_server.headers = { "cache-control" => "public, max-age=3600" }

  # Show full error reports.
  config.consider_all_requests_local = true
  config.cache_store = :null_store

  # Render exception templates for rescuable exceptions and raise for other exceptions.
  config.action_dispatch.show_exceptions = :rescuable

  # Disable request forgery protection in test environment.
  config.action_controller.allow_forgery_protection = false

  # Print deprecation notices to the stderr.
  config.active_support.deprecation = :stderr

  # Raises error for missing translations.
  # config.i18n.raise_on_missing_translations = true

  # Annotate rendered view with file names.
  # config.action_view.annotate_rendered_view_with_filenames = true

  # Raise error when a before_action's only/except options reference missing actions.
  config.action_controller.raise_on_missing_callback_actions = true
end
```

`config/initializers/cors.rb`, `filter_parameter_logging.rb`, `inflections.rb`,
`config/locales/en.yml`, `config/puma.rb`, `public/robots.txt`:

```ruby
# Be sure to restart your server when you modify this file.

# Avoid CORS issues when API is called from the frontend app.
# Handle Cross-Origin Resource Sharing (CORS) in order to accept cross-origin Ajax requests.

# Read more: https://github.com/cyu/rack-cors

# Rails.application.config.middleware.insert_before 0, Rack::Cors do
#   allow do
#     origins "example.com"
#
#     resource "*",
#       headers: :any,
#       methods: [:get, :post, :put, :patch, :delete, :options, :head]
#   end
# end
```

```ruby
# Be sure to restart your server when you modify this file.

# Configure parameters to be partially matched (e.g. passw matches password) and filtered from the log file.
# Use this to limit dissemination of sensitive information.
# See the ActiveSupport::ParameterFilter documentation for supported notations and behaviors.
Rails.application.config.filter_parameters += [
  :passw, :email, :secret, :token, :_key, :crypt, :salt, :certificate, :otp, :ssn, :cvv, :cvc
]
```

```ruby
# Be sure to restart your server when you modify this file.

# Add new inflection rules using the following format. Inflections
# are locale specific, and you may define rules for as many different
# locales as you wish. All of these examples are active by default:
# ActiveSupport::Inflector.inflections(:en) do |inflect|
#   inflect.plural /^(ox)$/i, "\\1en"
#   inflect.singular /^(ox)en/i, "\\1"
#   inflect.irregular "person", "people"
#   inflect.uncountable %w( fish sheep )
# end

# These inflection rules are supported but not enabled by default:
# ActiveSupport::Inflector.inflections(:en) do |inflect|
#   inflect.acronym "RESTful"
# end
```

```yaml
# Files in the config/locales directory are used for internationalization and
# are automatically loaded by Rails. If you want to use locales other than
# English, add the necessary files in this directory.
#
# To use the locales, use `I18n.t`:
#
#     I18n.t "hello"
#
# In views, this is aliased to just `t`:
#
#     <%= t("hello") %>
#
# To use a different locale, set it with `I18n.locale`:
#
#     I18n.locale = :es
#
# This would use the information in config/locales/es.yml.
#
# To learn more about the API, please read the Rails Internationalization guide
# at https://guides.rubyonrails.org/i18n.html.
#
# Be aware that YAML interprets the following case-insensitive strings as
# booleans: `true`, `false`, `on`, `off`, `yes`, `no`. Therefore, these strings
# must be quoted to be interpreted as strings. For example:
#
#     en:
#       "yes": yup
#       enabled: "ON"

en:
  hello: "Hello world"
```

```ruby
# This configuration file will be evaluated by Puma. The top-level methods that
# are invoked here are part of Puma's configuration DSL. For more information
# about methods provided by the DSL, see https://puma.io/puma/Puma/DSL.html.
#
# Puma starts a configurable number of processes (workers) and each process
# serves each request in a thread from an internal thread pool.
#
# You can control the number of workers using ENV["WEB_CONCURRENCY"]. You
# should only set this value when you want to run 2 or more workers. The
# default is already 1. You can set it to `auto` to automatically start a worker
# for each available processor.
#
# The ideal number of threads per worker depends both on how much time the
# application spends waiting for IO operations and on how much you wish to
# prioritize throughput over latency.
#
# As a rule of thumb, increasing the number of threads will increase how much
# traffic a given process can handle (throughput), but due to CRuby's
# Global VM Lock (GVL) it has diminishing returns and will degrade the
# response time (latency) of the application.
#
# The default is set to 3 threads as it's deemed a decent compromise between
# throughput and latency for the average Rails application.
#
# Any libraries that use a connection pool or another resource pool should
# be configured to provide at least as many connections as the number of
# threads. This includes Active Record's `pool` parameter in `database.yml`.
threads_count = ENV.fetch("RAILS_MAX_THREADS", 3)
threads threads_count, threads_count

# Specifies the `port` that Puma will listen on to receive requests; default is 3000.
port ENV.fetch("PORT", 3000)

# Allow puma to be restarted by `bin/rails restart` command.
plugin :tmp_restart

# Specify the PID file. Defaults to tmp/pids/server.pid in development.
# In other environments, only set the PID file if requested.
pidfile ENV["PIDFILE"] if ENV["PIDFILE"]
```

```text
# See https://www.robotstxt.org/robotstxt.html for documentation on how to use the robots.txt file
```

## Infrastructure (patterns)

`config/routes.rb`: everything under `scope :api, defaults: { format: :json }`, health as a proc:

```ruby
Rails.application.routes.draw do
  scope :api, defaults: { format: :json } do
    get "health", to: proc { [200, { "content-type" => "application/json" }, ['{"status":"ok"}']] }
    get "members", to: "members#index"
    get "members/:id/invoice", to: "invoices#show"
    get "members/:id/statement", to: "invoices#statement"
    post "members/:id/bookings", to: "bookings#create"
    delete "members/:id/bookings/:booking_id", to: "bookings#destroy"
    post "members/:id/credits", to: "credits#create"
  end
end
```

A controller: look up via the store singleton, render `{ error: ... }` with `:not_found` /
`:bad_request`, parse query params defensively:

```ruby
class InvoicesController < ApplicationController
  # GET /api/members/:id/invoice?month=2027-01
  def show
    member = Space.instance.member(params[:id])
    return render(json: { error: "member not found" }, status: :not_found) unless member

    month = parse_month or return
    render json: Invoice.new(Space.instance, member, month).to_h
  end

  # GET /api/members/:id/statement?from=2026-11&to=2027-01
  def statement
    member = Space.instance.member(params[:id])
    return render(json: { error: "member not found" }, status: :not_found) unless member

    from = parse_month(:from) or return
    to = parse_month(:to) or return
    return render(json: { error: "from must not be after to" }, status: :bad_request) if from > to

    render json: Statement.new(Space.instance, member, from, to).to_h
  end

  private

  # The month from the query, or nil after rendering a 400.
  def parse_month(key = :month)
    Date.strptime(params.fetch(key), "%Y-%m")
  rescue ArgumentError, KeyError, TypeError
    render(json: { error: "month must be YYYY-MM" }, status: :bad_request)
    nil
  end
end
```

## Stub convention

Ticket logic lives in plain-Ruby model classes built by the controller. The stubbed method has
`# TODO(<ID>): <one line>. Rules in the question description.` above it and a
neutral body (`{}`, `[]`, `0`) that is no hidden test's expected answer, or
`raise NotImplementedError, "<method> is not implemented yet"`. Reference:

```ruby
# Several months of invoices for one member, for GET /api/members/:id/statement.
class Statement
  def initialize(space, member, from, to)
    @space = space
    @member = member
    @from = from.beginning_of_month
    @to = to.beginning_of_month
  end

  # TODO(CWK-703): the statement as a Hash. The format and rules are in the question description.
  def to_h
    {}
  end
end
```

## Tests (RSpec request specs, in process)

`RSpec.describe "<Feature>", type: :request do ... end`, `get`/`post ..., as: :json`,
`expect(response).to have_http_status(:ok)`, `response.parsed_body`. No `require` line (`.rspec`
loads `rails_helper.rb`). Hidden example names start with the ticket id
(`it "CWK-701: adds GST at 18 percent"`). Reference sample file:

```ruby
RSpec.describe "Invoices (sample)", type: :request do
  it "bills a member's plan fee with GST" do
    get "/api/members/2/invoice", params: { month: "2027-01" }
    expect(response).to have_http_status(:ok)
    invoice = response.parsed_body
    expect(invoice["subtotal"]).to eq(11_000)
    expect(invoice["gst"]).to eq(1_980)
    expect(invoice["total"]).to eq(12_980)
  end

  it "books a meeting room" do
    post "/api/members/2/bookings", params: { room: "Kaveri", date: "2027-01-20", hours: 2 }, as: :json
    expect(response).to have_http_status(:created)
  end

  it "returns a statement over a range of months" do
    get "/api/members/2/statement", params: { from: "2026-12", to: "2027-01" }
    expect(response).to have_http_status(:ok)
    expect(response.parsed_body["months"].size).to eq(2)
  end
end
```

## Platform config (backend)

`framework: Ruby`, `environment: ruby@4.0`, `base: ruby`, `source: backend`, port 8000.

| | Command |
|---|---|
| build | `bundle install` |
| deploy | `bundle exec rails server -b 0.0.0.0 -p 8000` |
| tests | `bundle exec rspec spec --format documentation --format RspecJunitFormatter --out xunittest-report.xml` |
| sample_tests | `bundle exec rspec sample_spec --format documentation --format RspecJunitFormatter --out xunittest-report.xml` |
| xmlpath | `xunittest-report.xml` |
